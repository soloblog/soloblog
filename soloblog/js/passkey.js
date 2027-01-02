// Passkeys (passkeys.py): the browser half of the two WebAuthn
// ceremonies. The server sends options with binary fields as base64url;
// navigator.credentials wants ArrayBuffers, and the answer goes back as
// base64url again.
function _b64uToBuf(s) {
  s = s.replace(/-/g, '+').replace(/_/g, '/');
  while (s.length % 4) s += '=';
  return Uint8Array.from(atob(s), function (c) { return c.charCodeAt(0); }).buffer;
}
function _bufToB64u(buf) {
  var bin = '';
  new Uint8Array(buf).forEach(function (b) { bin += String.fromCharCode(b); });
  return btoa(bin).replace(/\+/g, '-').replace(/\//g, '_').replace(/=+$/, '');
}
// the browser's own converters where it has them (they keep up with the
// standard's new fields); the helpers above where it doesn't
function _creationOptions(opts) {
  if (PublicKeyCredential.parseCreationOptionsFromJSON) return PublicKeyCredential.parseCreationOptionsFromJSON(opts);
  opts.challenge = _b64uToBuf(opts.challenge);
  opts.user.id = _b64uToBuf(opts.user.id);
  (opts.excludeCredentials || []).forEach(function (c) { c.id = _b64uToBuf(c.id); });
  return opts;
}
function _requestOptions(opts) {
  if (PublicKeyCredential.parseRequestOptionsFromJSON) return PublicKeyCredential.parseRequestOptionsFromJSON(opts);
  opts.challenge = _b64uToBuf(opts.challenge);
  (opts.allowCredentials || []).forEach(function (c) { c.id = _b64uToBuf(c.id); });
  return opts;
}
function _passkeyStatus(id, text) {
  var el = document.getElementById(id);
  if (el) { el.textContent = text; paintStatus(el, 'text-error'); }
}
function passkeysSupported() { return !!(window.PublicKeyCredential && navigator.credentials); }
// the log in form says whether this device can make a passkey of its own
// (a fingerprint, a face, a PIN), so one is offered only where it works.
// A passkey belongs to a name, never to an IP address
document.addEventListener('DOMContentLoaded', async function () {
  var field = document.querySelector('input[name=passkey_able]');
  if (!field || !passkeysSupported() || /^[\d.]+$|:|\[/.test(location.hostname)) return;
  try {
    if (await PublicKeyCredential.isUserVerifyingPlatformAuthenticatorAvailable()) field.value = '1';
  } catch (e) { /* not said: not offered */ }
});
// from Settings > Security, with a name typed for it, or from the offer
// after logging in (data-next: where that goes on to)
async function addPasskey() {
  if (!passkeysSupported()) return _passkeyStatus('passkey-status', "This browser can't make passkeys");
  var name = document.getElementById('passkey-name');
  var next = document.getElementById('passkey-status').getAttribute('data-next');
  try {
    var opts = await (await fetch('/admin/passkeys/options', { method: 'POST' })).json();
    var cred = await navigator.credentials.create({ publicKey: _creationOptions(opts) });
    var body = {
      name: name ? name.value : (navigator.userAgentData && navigator.userAgentData.platform) || '',
      credential: typeof cred.toJSON === 'function' ? cred.toJSON() : {
        id: cred.id, rawId: _bufToB64u(cred.rawId), type: cred.type,
        response: {
          clientDataJSON: _bufToB64u(cred.response.clientDataJSON),
          attestationObject: _bufToB64u(cred.response.attestationObject),
          transports: cred.response.getTransports ? cred.response.getTransports() : []
        }
      }
    };
    var r = await (await fetch('/admin/passkeys/register', {
      method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body)
    })).json();
    if (r.error) return _passkeyStatus('passkey-status', r.error);
    location.href = next || '/admin/settings?tab=security&toast=' + encodeURIComponent('Passkey added');
  } catch (e) {
    // the person closed the prompt, or the device said no
    _passkeyStatus('passkey-status', e.name === 'InvalidStateError'
      ? 'This device already has a passkey here' : 'No passkey was added');
  }
}
// the sign-in page offers the passkey in the password field's own list as
// soon as it's tapped (conditional mediation), with no button to find. The
// button below still works; it ends this quiet request first, since a
// browser takes one at a time
var _passkeyAutofill = null;
async function passkeyAutofill() {
  if (!passkeysSupported() || !PublicKeyCredential.isConditionalMediationAvailable) return;
  try {
    if (!(await PublicKeyCredential.isConditionalMediationAvailable())) return;
    _passkeyAutofill = new AbortController();
    var opts = await (await fetch('/login/passkey/options', { method: 'POST' })).json();
    var cred = await navigator.credentials.get({ publicKey: _requestOptions(opts), mediation: 'conditional',
                                                 signal: _passkeyAutofill.signal });
    await _passkeySignIn(cred);
  } catch (e) {
    // ended for the button, or nothing chosen: nothing to say
  }
}
document.addEventListener('DOMContentLoaded', function () {
  if (document.querySelector('[data-passkey-autofill]')) passkeyAutofill();
});
async function loginWithPasskey() {
  if (!passkeysSupported()) return _passkeyStatus('passkey-login-status', "This browser can't use passkeys");
  if (_passkeyAutofill) { _passkeyAutofill.abort(); _passkeyAutofill = null; }
  try {
    var opts = await (await fetch('/login/passkey/options', { method: 'POST' })).json();
    var cred = await navigator.credentials.get({ publicKey: _requestOptions(opts) });
    await _passkeySignIn(cred);
  } catch (e) {
    _passkeyStatus('passkey-login-status', 'No passkey was used');
  }
}
async function _passkeySignIn(cred) {
  var body = typeof cred.toJSON === 'function' ? cred.toJSON() : {
    id: cred.id, rawId: _bufToB64u(cred.rawId), type: cred.type,
    response: {
      clientDataJSON: _bufToB64u(cred.response.clientDataJSON),
      authenticatorData: _bufToB64u(cred.response.authenticatorData),
      signature: _bufToB64u(cred.response.signature),
      userHandle: cred.response.userHandle ? _bufToB64u(cred.response.userHandle) : null
    }
  };
  var keep = document.getElementById('keep-signed-in');
  var r = await (await fetch('/login/passkey/verify' + (!keep || keep.checked ? '?keep=1' : ''), {
    method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body)
  })).json();
  if (r.error) return _passkeyStatus('passkey-login-status', r.error);
  location.href = r.redirect || '/';
}

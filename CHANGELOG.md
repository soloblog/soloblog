# Changelog

All notable changes to Soloblog are recorded here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and versions
follow [Semantic Versioning](https://semver.org/). Until 1.0, minor
versions may include breaking changes; they'll always be listed here.

## [Unreleased]

### Fixed

- The small buttons in a page's steps and cards are easy to read in every
  palette, where a pale one had mint words on mint
- A search result's highlight sits behind what it marks, so the palettes
  in Settings > Style keep their own colours

## [1.0.0-beta.2] - 2027-01-02

New tools for writing and images, a weekly summary by email, updates from
the admin on Fly.io, and many fixes: backups and moving host, phones,
keyboards and screen readers, and four for security.

### Added

- **Check before publishing**: switching **Published** on lists images
  without alt text, links that go nowhere, a template's sample text and a
  missing summary, and takes you to each one
- **Find and replace** in Posts and pages: change the same words in every
  post at once, after checking each match, with Undo
- **Focal point** for an image, in Media: covers, cards and galleries crop
  around the part you choose
- **End of section** in Insert, or a line that says `Section: End`: ordinary
  writing can follow a section without a heading
- **A weekly summary by email**, if you switch it on: views, top posts, new
  readers and what's waiting for you
- **A passkey is offered after you log in** with your password, so next time
  your fingerprint, face or PIN is enough
- **Each page fades into the next** on your site, with Animations on
- **Rows slide into place** in the admin's lists when one goes, comes back or
  moves
- **Update now on Fly.io**: a site on Fly.io can update itself from the
  admin, once its app has an `UPDATE_TOKEN`
- **Update now** is in Settings > Integrations > Updates and in Site
  health too, with the version your site runs
- `{year}` in the Footer note shows the current year
- **Open source licences**, linked from Help and Site health: every project
  Soloblog is made with, and its licence
- **Change a post's date**: Post settings > Publishing has a Date for a
  published post
- **Move host with a backup**: setup can restore a downloaded backup, and
  you log in with your old password
- **Sync images both ways**: this site to your bucket, or your bucket to
  this site - it copies only what's missing or different
- Restoring a bucket backup can bring back the bucket's images too
- **Pages under Home or Blog**: a page in the menu or footer can go under
  one of Soloblog's own pages, as it can under a page of yours
- Search lists Soloblog's own pages in your menu, like Blog or Archive,
  when their name matches
- Restoring a locked backup asks for the passphrase it was made with,
  when it isn't the one set now
- **A new server never starts empty by mistake**: when it can't open its
  newest backup, it asks to restore your site
- A post on your site has a button back to Posts and pages, beside Edit
- Admin lists open the tab you were on last, with the filters and sort
  you chose, in this browser
- Every password field has a button to show what's typed, and hide it
  again
- Site health > Log lists what your site's security policy kept out -
  an embed or a script from a site it doesn't trust - and on which page
- **Log in with a tap**: with a passkey set up, the login page offers it
  in the password field's own list
- **Pages open at once**: the browser loads a page on your site as the
  reader points at its link, and a post's view counts only if they open
  it
- With Cards one in a row, Title and summary puts each post's words under
  its picture, a wide card, or on the picture as Magazine's newest post
- **One animation for the whole site**: Same on every page, in Settings >
  Style > Motion, gives every post, page and section the site's way of
  appearing - or none

### Changed

- **A new site starts with a published welcome post**: what to set up
  first, how to write and where things are. Search engines are asked not
  to list it
- The admin, sign-in and setup pages are in Inter, a font made for screens.
  Your site's own fonts are as you set them
- Settings > Style is less than half as long: Settings presets start folded,
  with the one you use beside their name
- A long title wraps in the editor, where its end was cut off
- On a phone, Members' totals are two by two and each list's search is wider
- Sections appear in half the time and move less, so a fast scroll no
  longer waits for them
- Sections appear is a switch in Settings > Style > Motion, off to start
  with; a site that chose a way other than Fade keeps it
- With sections appearing, a post's writing comes into view block by
  block, with sections or without, and what's on the screen at first
  shows at once
- Magazine's newest post shows more of its picture: a lower card, its
  words in a box only as wide as they are
- Help lines in the admin, Site health and the guide say what they're
  about - "the post", "the passphrase" - instead of an "it" that only
  the label explains
- The posts list's Who can read filter is called Readers
- Words on an image - the banner, a Hero, a full-screen cover, a large
  post card, a project - sit in a frosted box in your site's colours,
  so they read on any image
- Settings > Email asks for your password only once you change the
  admin email
- Settings > Address and search is now URL and SEO, and the admin and
  Help say URL wherever they said address
- The admin and Help say image wherever they said picture
- The admin and Help say text where they said words, and the editor's
  tooltips no longer describe Bold or Italic in other words
- Two-factor login is called two-factor authentication (2FA)
- A slider's Move by itself is called Autoplay
- Fold headings and Fold contents are called Collapsible headings and
  Collapsible contents, like the editor's Collapsible block
- The admin and Help say restore where they said bring back
- The admin and Help say select where they said tick
- Each kind of section, Key: line and value has one name: Picture and
  text is Image and text, Pictures together is Images, A line after a
  picture is Captions, and second names like Stats or Timeline are only
  search words in Insert - a page with an old name needs the new one
- The newsletter's sign-up box under each post is off until you switch
  it on; a site that already shows it keeps it
- The newsletter's "Show it on the homepage too" is "Show it on the blog
  roll too" - it shows with the list of your posts, wherever that is
- The Numbers section's figures grow with the space they have, up to a
  launch page's size, and the words under them are easier to read
- Insert's Call to action, Hero, Testimonials, Bento grid, Story,
  Services and Reviews start with every part they can show - a second
  button, a photo, a cover, a button on a tile or step, how it works
- A sample's buttons show as buttons before their URL is filled in, and
  its images as a dashed box for you, left out for readers
- What an action did shows right beside its button - Save, Discard,
  Security, your own palette, replies, the contact and comment forms
- What's set on your host - the site, email, and cloud storage and
  backups - has its own tab, Site health > Environment, each under its
  own heading
- Site health's tabs run Status, Log, Environment, Info - from what's
  wrong to asking for help
- The editor's save dot stays round: filled when saved, a hollow ring
  when not, and a red dot with ! when a save fails

### Fixed

- The place a search result takes you to is marked without bending the
  coloured bar beside a changed setting
- Media and the image picker show a wide logo whole, not a few letters of it
- Numbers in the admin have their commas, and large files show in MB
- A screen reader has the right names for the admin's Filter button, the
  editor's views and template, and the image picker
- Clearer help lines in Settings, Stats and two-factor authentication
- Help has its own steps for a page's spacing and for sections that appear,
  and is easier to follow on backups, templates and a page's settings
- Help no longer calls a passkey a second step, or says Fly.io and Railway
  have a one-click button
- Every page has one main heading for a screen reader, also when the title
  is hidden: the Hero a page opens with, or the title itself
- A screen reader names each row of a Compare table, and each slider by its
  first image
- A table or code wider than the screen scrolls with the keyboard, and its
  name says which table or code it is
- Text that was hard to read: image credits, code, words on a coloured
  banner, the date on a page that shows when it was updated
- Logos, avatars and the header's icon load a small copy of the image
- **Update now** waits for your answer: it started the update while it was
  still asking, whatever you chose
- Settings' cards open and close smoothly: they stood still for a moment,
  then jumped
- When the check for a new version fails, Soloblog looks again in an hour
  instead of the next day
- Back to a long page returns to your place at once: with Smooth scrolling
  on, it scrolled all the way down from the top
- Numbers that count up start at 0: they showed their figure first
- A long contents list no longer makes the page jump as it opens
- Password managers no longer open over the name and email in the contact
  form, comments and the newsletter sign-up
- Custom CSS's help names the palette's variables correctly in British and
  Australian English
- On a phone, a link in a sentence of a post sits in its line, with no
  gap after it
- Site health's Open Search engines opens that panel of Settings > URL
  and SEO, and the hosting guide names URL and SEO
- Settings > Integrations > Environment shows a setting saved in
  Soloblog, like a Resend key, as Set, with a link to it
- Going back to an admin page left on another tab no longer makes the
  whole page, menu and all, flash
- Preview mode stays on the page you went to in it when you change a
  setting, instead of going back to the one it opened on
- A post is dated the day it's first published, not the day its draft was
  started
- A large post card, and Magazine's smaller ones, open from anywhere on
  them, not only the title, and a middle click opens any post card in
  a new tab
- An image deleted while cloud storage can't be reached is deleted from
  the bucket later, and no longer comes back with Sync images
- Pictures in a wide or full section, a gallery and a full-screen cover
  are sharp - they loaded a copy sized for the column and looked soft
- A Story with pictures finishes loading - its pictures kept being
  picked again, so the page never settled
- The banner shows above the list of your posts at /blog when your
  homepage is a page, instead of nowhere
- The page that's your homepage is listed as a page in Posts and pages,
  and the list's count says how many posts and how many pages it has
- Bold, italic or a line through text isn't shown in the editor until
  its closing mark is typed, as the preview shows it
- A footnote's text no longer looks like a URL in the editor
- Back leaves a post after following its contents or heading links,
  instead of going back through each heading
- A Hero's heading has no copy-link button beside it, so it stays centred
  on a phone
- Typing in Chinese, Japanese or Korean, Enter confirms the word in the
  post title and the editor's searches
- Restoring a backup made with an older passphrase brings its images back
  too
- A damaged backup no longer stops a new server from starting
- A Buttons line in a Call to action or a Hero shows its buttons on the
  card, instead of repeating the last one
- Links, lists, quotes and paragraph spacing in a section's words look as
  they do in the rest of the post
- A section after ordinary writing sits as close as a heading does,
  instead of leaving a big gap above it
- The space under a section is the same for every kind of section
- On a page with writing of its own, two sections in a row are spaced
  like headings too
- Words under a Menu section's dishes show, instead of being left out
- Post settings say when Settings turns something off for that post or
  page, with a link to change it
- The post chosen as the homepage follows the contents' settings for
  pages, as the side panels already did
- Post settings list each choice once, instead of the site's twice
- A cloud storage endpoint works as the storage company shows it, without
  https://
- Backup and import says what's wrong with a cloud storage endpoint,
  instead of showing an error page
- Site health says when cloud storage is connected but has no backup
  yet, instead of asking to connect it and to check backups that don't
  exist
- A failed automatic backup stays in Site health after a restart, until
  one works
- When the bucket refuses, Backup and import says what's wrong and which
  setting to check, instead of the bucket's raw reply
- What Back up now, Sync images, Restore, Verify a backup, Check again
  and similar buttons did shows beside them, not at the top of the page
- Recent backups lists the newest three, with the rest under Older
  backups - every kept backup can be restored
- The restore screen and the message after a restore count "1 revision"
  and "110 revisions", not "revision(s)"
- Restore on a bucket backup brings the Restore card into view and says
  which backup it's from
- Backup and import and Site health say when images haven't reached your
  bucket
- On a tall window, the section after a Story follows at its usual gap,
  instead of after a screen of empty space
- The page chosen as the homepage stays out of the list of posts and the
  feeds by itself, and search finds it at the homepage's address
- Backup and import shows straight away; Cloud storage fills in once
  your bucket answers
- On the Pinned tab, what a row's button did shows beside its own group
- A folded Settings card's summary goes when it's opened
- Screen readers hear on/off settings as switches and which tab or page
  you're on, and no longer read out icons or the reading bar
- Copy buttons say Couldn't copy when the browser refuses, instead of
  Copied
- A code block too wide for the page can be scrolled with the keyboard
- Grey text and lines no longer take a faint pink tint in some browsers
- A post's cover image loads first, so the post shows sooner
- Phones no longer capitalise or correct a post's URL or the setup token
- Logging out clears the browser's copy of admin pages
- On an iPhone, the page and its floating buttons keep clear of the
  camera notch and the home bar
- A dark site no longer flashes white while a page loads, nor a light
  site dark
- The editor's save dot shows saved, not saved and errors by its shape
  too, not only its colour
- Browsers can fill in a commenter's name and email
- Reordering a list, Esc puts a dragged row back, and a screen reader
  hears where a moved row went
- On a phone, a confirm box's three buttons stack in the order they're
  read, Save last
- The comment form's Name and Email have labels that stay while you
  type, and the email's reason stays under it
- Images in the image picker, and the Move, Rename and Add to menu
  buttons on the Pinned tab, are real buttons a keyboard and a screen
  reader know
- In the contents, a heading's sub-headings fold by an arrow beside its
  link, so the link only goes to the heading
- A field left wrong - empty, or not an email - shows it, and a screen
  reader hears it, until it's put right
- Slides and the gallery slider are named for screen readers, which
  hear the count change, and the slider's arrows are in your site's
  language
- Menus move with the arrow keys, and one opened from the keyboard
  starts on its first item
- In Windows High Contrast, the chosen menu item, tab or page, a picked
  image and the editor's section lines still show
- The editor's toolbar is one stop for Tab: the arrow keys go along its
  buttons
- The header menu shows the page you're on
- A folding section's heading is a heading for screen readers too, with
  the button that folds it inside, and find in page opens a folded one
- The editor's Help opens over the page as a dialog: Esc closes it, and
  the keyboard goes back to what opened it
- A wrong password or two-factor code is marked on its field, and a
  screen reader reads the error with it
- Pages show sooner: the site's scripts load alongside the page instead
  of holding it up
- Site health says the HTTPS certificate's date in its title, as it does
  the domain's
- A Story's images come in one after another with the scroll, in step with
  their words, instead of changing all at once
- On the setup, restore and reset pages too, an error is marked on the
  field it's about and read with it
- After an update that rewords Site health's certificate, domain or
  email checks, the new words show straight away
- Help's contents list each heading's words only - not part of its
  fold button
- Each settings panel's title is a heading for screen readers too, with
  the button that opens and closes it inside
- On a phone, a file's details in Media open over the page as a dialog:
  Esc closes them, and the keyboard goes back to where it was
- On a phone, Post settings open over the editor as a dialog: Esc closes
  them, and the keyboard goes back to Settings
- The editor's Go to list always ends with Insert a section…, and on a
  phone it opens the bar's own grid of sections
- On a phone, the admin menu opens over the page as a dialog: Esc closes
  it, and the keyboard goes back to the menu button
- A site whose posts are in Arabic reads right to left, galleries and
  slides included
- On a phone, two fingers zoom the page in the lightbox; a swipe still
  moves to the next image
- A button that's working keeps the keyboard's place, and a screen
  reader says it's working
- A date like 1/2/2025 in a post stays as written, instead of turning
  into ½/2025
- The sitemap lists your Contact, Newsletter, Links and Wiki pages while
  they're on, and leaves out password-protected posts and a page that
  only links somewhere else

### Security

- Another site can't load the admin's pages or data into its own
- On an HTTPS site the admin's login cookie is __Host-blog_session,
  which only this site can set; you stay signed in through the change
- On the admin's pages, browsers let scripts write HTML only through
  Soloblog's own checked policies (Trusted Types); on the site's pages
  they report where a script doesn't
- A post with text made to slow the site down, such as one you import, can't
  freeze it

## [1.0.0-beta] - 2026-11-17

The first public release: a blog and personal website for one person,
run on your own server or hosting account. The
[user guide](docs/guide/README.md) covers everything in detail.

### Added

- Markdown editor with a matching preview, drafts, scheduling, private
  preview links and version history
- 31 templates and 41 kinds of section, from recipes and resumes to
  pricing, portfolios and slides
- 12 starting styles and 35 colour palettes with dark mode, or your own
  colours
- Media library with galleries, alt text, stock photos, audio and video
- Comments, a newsletter, a contact form, and free or paid members
  through Stripe
- RSS, the fediverse, webmentions and Bluesky sharing; visitor pages in
  23 languages
- Import from WordPress, Ghost, Medium, Substack or a folder of markdown
- An API, Micropub and an MCP server for apps and AI assistants
- Backups, passkeys, two-factor login and Site health
- A built-in guide, searchable from any admin page
- One-click hosting, your own server or a computer at home

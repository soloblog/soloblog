-- Sections come into view with an animation only once Sections appear is
-- turned on. A site that chose its own way for them before keeps it: the
-- switch is written out on. Fade was the way every site had without
-- choosing, so it doesn't count as a choice.
INSERT INTO settings (key, value)
SELECT 'sections_appear', '1'
WHERE EXISTS (SELECT 1 FROM settings WHERE key = 'section_motion' AND value NOT IN ('', 'fade', 'none'))
ON CONFLICT(key) DO NOTHING;

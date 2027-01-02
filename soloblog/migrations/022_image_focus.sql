-- The part of an image to keep in view where it's cropped, as "across down"
-- in percent ("30 20"). Empty is the middle, as every image was.
ALTER TABLE image_meta ADD COLUMN focus TEXT NOT NULL DEFAULT '';

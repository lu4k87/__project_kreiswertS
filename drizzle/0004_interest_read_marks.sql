-- Until now an open interest always counted as read for its sender, whatever the mark said. From now on the mark alone
-- decides (a changed quantity is news for the sender), so the open interests already sent are marked as seen.
UPDATE "listing_interests" SET "sender_read_at" = "created_at" WHERE "status" = 'pending' AND "sender_read_at" IS NULL;

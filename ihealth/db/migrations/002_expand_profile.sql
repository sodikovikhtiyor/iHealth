-- Add lifestyle and extended fields to user_profile

ALTER TABLE user_profile ADD COLUMN lifestyle_smoking TEXT;
ALTER TABLE user_profile ADD COLUMN lifestyle_alcohol TEXT;
ALTER TABLE user_profile ADD COLUMN lifestyle_exercise TEXT;
ALTER TABLE user_profile ADD COLUMN lifestyle_sleep TEXT;
ALTER TABLE user_profile ADD COLUMN past_surgeries TEXT;   -- JSON array
ALTER TABLE user_profile ADD COLUMN family_history TEXT;   -- JSON array
ALTER TABLE user_profile ADD COLUMN emergency_contact TEXT;

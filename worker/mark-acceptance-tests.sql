ALTER TABLE author_submissions ADD COLUMN record_kind TEXT NOT NULL DEFAULT 'public_unverified' CHECK (record_kind IN ('public_unverified', 'acceptance_test'));

UPDATE author_submissions
SET record_kind = 'acceptance_test'
WHERE id IN (
    '5dc4971d-7b1a-4aaf-9a5e-719f69b11c13',
    '437c76d4-d2d3-4e1a-97b2-d5b83eec4a3c',
    '942295ee-cdd2-496f-8fbe-79f69a5c5fc5',
    'a292c1cc-be82-43b3-909e-0e25d522e8b9',
    'e6aff0c7-5872-4a4b-b824-68f8cf60817b'
);

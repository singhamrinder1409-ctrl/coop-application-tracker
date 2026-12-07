-- Evaluated separately in disposable databases; neither is added to schema.sql.
-- name: interview_time
CREATE INDEX idx_final_interview_time ON Interview(scheduled_at, application_id);

-- name: application_date
CREATE INDEX idx_final_application_date ON Application(date_applied, application_id, priority);

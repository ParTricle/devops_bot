CREATE TABLE emails (
    id SERIAL PRIMARY KEY,
    email VARCHAR(255) NOT NULL
);

CREATE TABLE phones (
    id SERIAL PRIMARY KEY,
    phone VARCHAR(50) NOT NULL
);

INSERT INTO emails (email) VALUES
('ivan@example.com'),
('anna@example.com');

INSERT INTO phones (phone) VALUES
('+7 (900) 000-00-01'),
('+7 (900) 000-00-02');


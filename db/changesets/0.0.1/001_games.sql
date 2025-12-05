--liquibase formatted sql
--changeset dbykov:1

CREATE TABLE game_statuses (
    status VARCHAR(2) PRIMARY KEY,
    description VARCHAR(255) NOT NULL
);

INSERT INTO game_statuses (status, description) VALUES ('I', 'In Progress');
INSERT INTO game_statuses (status, description) VALUES ('D', 'Done');
INSERT INTO game_statuses (status, description) VALUES ('F', 'Failed');

CREATE TABLE games (
    id INT PRIMARY KEY GENERATED ALWAYS AS IDENTITY,
    externalId BYTEA NOT NULL CHECK (length(externalId) = 16) UNIQUE,
    ts TIMESTAMPTZ NOT NULL,
    parsing_status VARCHAR(2) NOT NULL,
    parsing_start_ts TIMESTAMPTZ NOT NULL,
    parsing_end_ts TIMESTAMPTZ,
    simulation_status VARCHAR(2),
    simulation_start_ts TIMESTAMPTZ,
    simulation_end_ts TIMESTAMPTZ,
    iversion INT NOT NULL,
    version VARCHAR NOT NULL,
    playerNumber INT NOT NULL,
    spectatorNumber INT NOT NULL,
    teamNumber INT NOT NULL,
    winnerTeam INT,
    map VARCHAR NOT NULL,
    CONSTRAINT fk_parsing_status FOREIGN KEY (parsing_status) REFERENCES game_statuses(status),
    CONSTRAINT fk_simulation_status FOREIGN KEY (simulation_status) REFERENCES game_statuses(status)
);

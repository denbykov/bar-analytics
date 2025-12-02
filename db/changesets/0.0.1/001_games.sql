--liquibase formatted sql
--changeset dbykov:1

CREATE TABLE games (
    id BYTEA NOT NULL CHECK (length(id) = 16),
    iversion INT NOT NULL,
    ts TIMESTAMPTZ NOT NULL,
    version VARCHAR NOT NULL,
    playerNumber INT NOT NULL,
    spectatorNumber INT NOT NULL,
    teamNumber INT NOT NULL,
    winnerTeam INT,
    map VARCHAR NOT NULL,
    CONSTRAINT pk_games PRIMARY KEY (id)
);

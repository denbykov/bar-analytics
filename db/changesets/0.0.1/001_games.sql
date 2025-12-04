--liquibase formatted sql
--changeset dbykov:1

CREATE TABLE games (
    id INT PRIMARY KEY GENERATED ALWAYS AS IDENTITY,
    externalId BYTEA NOT NULL CHECK (length(externalId) = 16) UNIQUE,
    iversion INT NOT NULL,
    ts TIMESTAMPTZ NOT NULL,
    version VARCHAR NOT NULL,
    playerNumber INT NOT NULL,
    spectatorNumber INT NOT NULL,
    teamNumber INT NOT NULL,
    winnerTeam INT,
    map VARCHAR NOT NULL
);

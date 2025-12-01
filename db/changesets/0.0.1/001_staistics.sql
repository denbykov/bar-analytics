--liquibase formatted sql
--changeset dbykov:1

CREATE TABLE statistics (
    gameId INT NOT NULL,
    frame INT NOT NULL,
    second DOUBLE PRECISION NOT NULL,
    playerId INT NOT NULL,
    teamId INT NOT NULL,
    allyTeamId INT NOT NULL,

    m_currentLevel DOUBLE PRECISION NOT NULL,
    m_storage DOUBLE PRECISION NOT NULL,
    m_pull DOUBLE PRECISION NOT NULL,
    m_income DOUBLE PRECISION NOT NULL,
    m_expense DOUBLE PRECISION NOT NULL,
    m_share DOUBLE PRECISION NOT NULL,
    m_sent DOUBLE PRECISION NOT NULL,
    m_received DOUBLE PRECISION NOT NULL,
    m_excess DOUBLE PRECISION NOT NULL,

    e_currentLevel DOUBLE PRECISION NOT NULL,
    e_storage DOUBLE PRECISION NOT NULL,
    e_pull DOUBLE PRECISION NOT NULL,
    e_income DOUBLE PRECISION NOT NULL,
    e_expense DOUBLE PRECISION NOT NULL,
    e_share DOUBLE PRECISION NOT NULL,
    e_sent DOUBLE PRECISION NOT NULL,
    e_received DOUBLE PRECISION NOT NULL,
    e_excess DOUBLE PRECISION NOT NULL,

    CONSTRAINT pk_statistics PRIMARY KEY (gameId, frame, playerId)
);

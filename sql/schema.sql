-- Modelagem do registro de retorno interno de material (dados simulados)

CREATE TABLE IF NOT EXISTS areas (
    id          INTEGER PRIMARY KEY,
    nome        TEXT NOT NULL UNIQUE,
    responsavel TEXT
);

CREATE TABLE IF NOT EXISTS materiais (
    id   INTEGER PRIMARY KEY,
    nome TEXT NOT NULL UNIQUE
);

CREATE TABLE IF NOT EXISTS registros (
    id          INTEGER PRIMARY KEY,
    data        DATE NOT NULL,
    area_id     INTEGER NOT NULL REFERENCES areas(id),
    material_id INTEGER NOT NULL REFERENCES materiais(id),
    peso_t      REAL NOT NULL CHECK (peso_t > 0),
    conforme    INTEGER NOT NULL CHECK (conforme IN (0, 1)), -- 1 = separado corretamente na origem
    destino     TEXT NOT NULL CHECK (destino IN ('consumo_interno', 'descarte', 'retrabalho'))
);

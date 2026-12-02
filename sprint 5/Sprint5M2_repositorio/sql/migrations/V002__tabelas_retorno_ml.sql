-- Migração Preservadora V002: Tabelas de Retorno Analítico ML (Fecha Pendência P1.1)
-- Nenhuma instrução DROP/TRUNCATE: preserva integralmente dados transacionais existentes.

CREATE TABLE IF NOT EXISTS ml_execucao (
    id_execucao BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    codigo_lote VARCHAR(40) NOT NULL UNIQUE,
    versao_modelo VARCHAR(32) NOT NULL,
    data_corte DATE NOT NULL,
    sha256_manifesto CHAR(64) NOT NULL,
    sha256_protegidos CHAR(64) NOT NULL,
    intrusos_protegidos INT UNSIGNED NOT NULL DEFAULT 0,
    m2_individual_bloqueado TINYINT(1) NOT NULL DEFAULT 1,
    criado_em TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT chk_ml_exec_zero_intrusos CHECK (intrusos_protegidos = 0)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS ml_modelo (
    id_modelo BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    id_execucao BIGINT UNSIGNED NOT NULL,
    tarefa ENUM('M1', 'M2') NOT NULL,
    algoritmo VARCHAR(64) NOT NULL,
    sha256_artefato CHAR(64) NOT NULL,
    limiar_operacional DECIMAL(10, 8) NULL,
    roc_auc_teste DECIMAL(6, 4) NOT NULL,
    ap_teste DECIMAL(6, 4) NULL,
    UNIQUE KEY uk_ml_modelo_exec_tarefa (id_execucao, tarefa),
    CONSTRAINT fk_ml_modelo_exec FOREIGN KEY (id_execucao) REFERENCES ml_execucao (id_execucao)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS ml_score_credito (
    id_score BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    id_execucao BIGINT UNSIGNED NOT NULL,
    id_imovel BIGINT UNSIGNED NOT NULL,
    exercicio SMALLINT UNSIGNED NOT NULL,
    probabilidade_m1 DECIMAL(10, 8) NOT NULL,
    alerta_apoio_preventivo TINYINT(1) NOT NULL,
    revisao_humana_obrigatoria TINYINT(1) NOT NULL DEFAULT 1,
    UNIQUE KEY uk_ml_score_exec_imovel_ano (id_execucao, id_imovel, exercicio),
    CONSTRAINT chk_ml_prob_intervalo CHECK (probabilidade_m1 >= 0.0 AND probabilidade_m1 <= 1.0),
    CONSTRAINT chk_ml_revisao_humana CHECK (revisao_humana_obrigatoria = 1),
    CONSTRAINT fk_ml_score_exec FOREIGN KEY (id_execucao) REFERENCES ml_execucao (id_execucao)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS ml_metrica_grupo (
    id_metrica_grupo BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    id_execucao BIGINT UNSIGNED NOT NULL,
    dimensao VARCHAR(32) NOT NULL,
    subgrupo VARCHAR(64) NOT NULL,
    suporte_n INT UNSIGNED NOT NULL,
    prevalencia DECIMAL(8, 6) NOT NULL,
    taxa_positiva_prevista DECIMAL(8, 6) NOT NULL,
    tpr DECIMAL(8, 6) NOT NULL,
    fpr DECIMAL(8, 6) NOT NULL,
    UNIQUE KEY uk_ml_metrica_grupo (id_execucao, dimensao, subgrupo),
    CONSTRAINT fk_ml_metrica_exec FOREIGN KEY (id_execucao) REFERENCES ml_execucao (id_execucao)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

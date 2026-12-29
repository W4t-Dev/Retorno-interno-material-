-- Consultas de acompanhamento do retorno interno (dados simulados)

-- 1. Volume reaproveitado por mês
SELECT strftime('%Y-%m', data) AS mes,
       ROUND(SUM(peso_t), 1)   AS volume_t
FROM registros
WHERE destino = 'consumo_interno'
GROUP BY mes
ORDER BY mes;

-- 2. Volume por área e percentual de conformidade
SELECT a.nome AS area,
       ROUND(SUM(r.peso_t), 1)                              AS volume_total_t,
       ROUND(100.0 * AVG(r.conforme), 1)                    AS pct_conforme
FROM registros r
JOIN areas a ON a.id = r.area_id
GROUP BY a.nome
ORDER BY pct_conforme DESC;

-- 3. Evolução da qualidade da separação (conformidade por mês)
SELECT strftime('%Y-%m', data)      AS mes,
       ROUND(100.0 * AVG(conforme), 1) AS pct_conforme
FROM registros
GROUP BY mes
ORDER BY mes;

-- 4. Destino do material (quanto volta ao processo x descarte x retrabalho)
SELECT destino,
       ROUND(SUM(peso_t), 1) AS volume_t,
       COUNT(*)              AS registros
FROM registros
GROUP BY destino
ORDER BY volume_t DESC;

-- 5. Economia estimada (preço fictício de R$ 450/t de insumo externo evitado)
SELECT ROUND(SUM(peso_t), 1)        AS volume_reaproveitado_t,
       ROUND(SUM(peso_t) * 450, 2)  AS economia_estimada_rs
FROM registros
WHERE destino = 'consumo_interno';

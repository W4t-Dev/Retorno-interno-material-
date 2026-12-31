# Reaproveitamento de Material Interno em Planta Siderúrgica

> Case de portfólio anonimizado. Nenhum dado interno de empresa é divulgado aqui:
> os registros usados no código são **simulados** e os resultados reais são
> descritos apenas de forma qualitativa.

## 🚀 Demonstração ao vivo

**👉 [Abrir o dashboard publicado](https://iwsdymsfiejffu7nzejmuq.streamlit.app/)**

Dashboard em Streamlit com visual clean (navy/teal), cartões de KPI,
**meta x realizado** com barra de progresso (meta simulada de 1.800 t
reaproveitadas), **ranking de áreas** por conformidade — destacando as que
estão abaixo de 80% e precisam de atenção —, filtros por área, período e
destino, evolução mensal da conformidade, formulário de registro de
entregas, **importação e exportação de planilha** (Excel/CSV) e
persistência em SQLite — tudo com dados simulados.

## O problema

Material metálico gerado durante a produção chegava misturado e sem
identificação, gerando retrabalho de separação e descarte do que poderia
voltar ao processo — enquanto a planta comprava insumo externo para suprir
a produção.

## Minha atuação

A ideia do projeto nasceu de uma dificuldade que eu e um colega vivíamos na
operação. Fomos coautores da proposta de retorno interno e assumimos
principalmente a frente de **identificação do material** e **treinamento dos
motoristas** que faziam as entregas, trabalhando com cerca de seis a sete
áreas que entregavam materiais não conformes.

A maior dificuldade foi fazer essas áreas separarem o material corretamente
na origem. Com critério claro de descarte, orientação dos motoristas,
responsável definido por área e registro mensal do ganho, o material passou
a chegar identificado e ser destinado ao local correto — sem precisar
colocar máquinas para refazer o serviço de separação.

## A solução implantada

1. **Triagem na área** — cada área separa o próprio material na origem.
2. **Critério de descarte** — padrão claro do que pode ser reaproveitado.
3. **Direcionamento ao consumo interno** — material aproveitável volta ao processo.
4. **Responsável por área** — uma referência definida em cada área.
5. **Registro mensal** — volume e ganho acompanhados mês a mês.

## Resultados

- Milhares de toneladas reaproveitadas.
- Economia relevante validada internamente (valores omitidos por confidencialidade).
- Fim do retrabalho de separação com máquinas.
- Menos dependência de compra de insumo externo e áreas mais organizadas.

**Aprendizado central:** o problema raramente é o material — é a falta de
critério, responsável e registro.

## Evolução com tecnologia (este repositório)

Para evoluir o controle do projeto, desenvolvi uma versão digital do
registro de retorno interno, com dados simulados:

- `dados/registros_simulados.csv` — registros fictícios de entregas por área,
  tipo de material, peso, conformidade e destino.
- `sql/schema.sql` — modelagem do banco (áreas, materiais e registros).
- `sql/consultas.sql` — consultas de volume por área e mês, percentual de
  conformidade, evolução da qualidade da separação e economia estimada.
- `app/dashboard.py` — dashboard em Streamlit com indicadores, gráficos,
  acompanhamento de meta e aba de registro de entregas (formulário).
- `app/logica.py` — lógica pura (filtragem, métricas, conformidade mensal),
  separada da interface para ser testável.
- `app/banco.py` — persistência em SQLite: gera o banco a partir do CSV
  simulado, carrega os registros e grava novas entregas com validação.
- `app/planilha.py` — importação e exportação de planilha: lê Excel/CSV
  no formato brasileiro (vírgula decimal, data dd/mm/aaaa), valida linha
  a linha apontando os problemas, gera o modelo para baixar e exporta o
  recorte filtrado em CSV ou Excel.
- `dados/criar_banco.py` — script de carga do banco (`python dados/criar_banco.py`).
- `tests/` — testes automatizados da lógica e do banco.

### Como rodar o dashboard

```bash
pip install -r requirements.txt
streamlit run app/dashboard.py
```

O dashboard lê os registros de um banco **SQLite** gerado automaticamente
a partir do CSV simulado na primeira execução (o arquivo `.db` não é
versionado). Tem filtros na barra lateral (área, período/mês e destino);
métricas e gráficos são recalculados sobre o recorte selecionado, incluindo
o gráfico de evolução mensal da conformidade na origem. Na aba
**Registrar entrega**, um formulário grava novas entregas no banco e as
métricas refletem o registro na hora. Na aba **Importar / Exportar** dá
para baixar um modelo de planilha, enviar o arquivo preenchido (Excel ou
CSV), conferir a prévia com as linhas problemáticas apontadas e confirmar
a importação — os registros entram no banco e já aparecem nos KPIs,
gráficos, ranking e meta. Na mesma aba, o recorte filtrado pode ser
baixado em CSV ou Excel, em formato brasileiro.

### Como rodar os testes

```bash
python -m unittest discover -s tests
```

### Docker

Para rodar o dashboard com Docker, sem instalar nada na máquina:

```bash
docker build -t retorno-interno .
docker run --rm -p 8501:8501 retorno-interno
```

Depois é só abrir http://localhost:8501 no navegador.

## Publicação

O dashboard está publicado no **Streamlit Cloud**:
https://iwsdymsfiejffu7nzejmuq.streamlit.app/

> Observação: registros feitos pelo formulário ou importados por planilha
> na nuvem não persistem entre reinicializações do app (filesystem
> efêmero) — é uma demonstração com dados simulados.

## Roadmap

- [x] Filtros por área, período e destino no dashboard
- [x] Gráfico de evolução mensal da conformidade na origem
- [x] Testes automatizados da lógica e do banco
- [x] Formulário de registro de entregas
- [x] Migrar o CSV simulado para SQLite
- [x] Publicar o dashboard no Streamlit Cloud — https://iwsdymsfiejffu7nzejmuq.streamlit.app/
- [x] Visual clean com cartões de KPI e aviso de dados simulados
- [x] Meta x realizado com barra de progresso (meta simulada)
- [x] Ranking de áreas por conformidade, com alerta abaixo de 80%
- [x] Importação de planilha (Excel/CSV) com modelo, validação e prévia
- [x] Exportação do recorte filtrado em CSV e Excel
- [ ] CI no GitHub Actions rodando os testes a cada push
- [x] Dockerfile para rodar o dashboard em container

## Tecnologias

Python · SQL · SQLite · Streamlit · Pandas

## Sobre mim

Operador de processo siderúrgico com atuação como classificador, estudante de
Análise e Desenvolvimento de Sistemas, em transição para desenvolvimento e
liderança — unindo experiência de operação industrial com Python, dados e
automação de processos.

- LinkedIn: https://www.linkedin.com/in/igor-costa-de-oliveira
- GitHub: https://github.com/W4t-Dev

# Retorno Interno de Material

[Ver o dashboard](https://iwsdymsfiejffu7nzejmuq.streamlit.app/)

Trabalho em siderurgia desde 2018, hoje como classificador de materiais.
Este projeto nasceu de um problema que eu e um colega vivíamos na
operação: material aproveitável chegava misturado, sem identificação, e
acabava descartado — enquanto a planta comprava insumo de fora.

A gente montou um processo para esse material voltar ao consumo interno:
cada área separa o próprio material na origem, com critério claro do que
pode ser reaproveitado, responsável definido por área e registro mensal
do volume. Nossa frente foi principalmente a identificação do material e
o treinamento dos motoristas que faziam as entregas. Eram umas seis ou
sete áreas entregando material não conforme, e a maior dificuldade foi
fazer a separação certa na origem.

Com o tempo, o material passou a chegar identificado e ir para o lugar
certo, sem precisar de máquina refazendo a separação. Foram milhares de
toneladas reaproveitadas e uma economia relevante, validada internamente.

O que aprendi: o problema raramente é o material. É a falta de critério,
de responsável e de registro.

## Este repositório

Aqui está a versão de portfólio do controle desse projeto. Os dados são
simulados — nenhum número interno da empresa aparece aqui.

O dashboard é em Streamlit, com os registros num banco SQLite. Dá para
filtrar por área, mês e destino, ver a meta de reaproveitamento contra o
realizado (meta simulada de 1.800 t), o ranking das áreas por
conformidade e a evolução mensal da separação. Também tem formulário
para registrar entrega e uma aba para importar e exportar planilha
(Excel/CSV no formato brasileiro, com validação linha a linha e prévia
antes de gravar).

Arquivos principais:

- `dados/registros_simulados.csv` — entregas fictícias por área, material,
  peso, conformidade e destino
- `sql/schema.sql` e `sql/consultas.sql` — modelagem do banco e consultas
  de volume, conformidade e economia estimada
- `app/dashboard.py` — a tela do dashboard
- `app/logica.py` — as contas, separadas da tela para dar para testar
- `app/banco.py` — o SQLite: cria o banco a partir do CSV e grava as
  entregas novas
- `app/planilha.py` — importação e exportação de planilha
- `tests/` — testes automatizados da lógica, do banco e da planilha

## Como rodar

```bash
pip install -r requirements.txt
streamlit run app/dashboard.py
```

O banco SQLite é criado sozinho na primeira execução, a partir do CSV
simulado. Na versão publicada, o que você registrar ou importar não fica
salvo quando o app reinicia — é demonstração, com dado simulado.

Testes:

```bash
python -m unittest discover -s tests
```

Com Docker:

```bash
docker build -t retorno-interno .
docker run --rm -p 8501:8501 retorno-interno
```

Depois é abrir http://localhost:8501.

## O que já fiz e o que falta

- [x] Filtros por área, mês e destino
- [x] Evolução mensal da conformidade
- [x] Registro de entrega pelo formulário
- [x] Banco SQLite no lugar do CSV solto
- [x] Meta x realizado e ranking das áreas
- [x] Importar e exportar planilha, com validação
- [x] Testes automatizados e Dockerfile
- [x] Publicado no Streamlit Cloud
- [ ] CI no GitHub Actions rodando os testes a cada push
- [ ] Versão em Power BI, com modelo estrela e DAX

## Tecnologias

Python, SQL, SQLite, Streamlit e Pandas.

## Contato

[LinkedIn](https://www.linkedin.com/in/igor-costa-de-oliveira) ·
[GitHub](https://github.com/W4t-Dev)

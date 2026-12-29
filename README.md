# Reaproveitamento de Material Interno em Planta Siderúrgica

> Case de portfólio anonimizado. Nenhum dado interno de empresa é divulgado aqui:
> os registros usados no código são **simulados** e os resultados reais são
> descritos apenas de forma qualitativa.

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
- `app/dashboard.py` — dashboard em Streamlit com indicadores, gráficos e
  acompanhamento de meta.
- `app/logica.py` — lógica pura (filtragem, métricas, conformidade mensal),
  separada da interface para ser testável.
- `tests/test_logica.py` — testes automatizados da lógica.

### Como rodar o dashboard

```bash
pip install -r requirements.txt
streamlit run app/dashboard.py
```

O dashboard tem filtros na barra lateral (área, período/mês e destino);
métricas e gráficos são recalculados sobre o recorte selecionado, incluindo
o gráfico de evolução mensal da conformidade na origem.

### Como rodar os testes

```bash
python -m unittest discover -s tests
```

## Roadmap

- [x] Filtros por área, período e destino no dashboard
- [x] Gráfico de evolução mensal da conformidade na origem
- [x] Testes automatizados da lógica
- [ ] Formulário de registro de entregas
- [ ] Migrar o CSV simulado para SQLite
- [ ] Publicar o dashboard no Streamlit Cloud

## Tecnologias

Python · SQL · Streamlit · Pandas

## Sobre mim

Operador de processo siderúrgico com atuação como classificador, estudante de
Análise e Desenvolvimento de Sistemas, em transição para desenvolvimento e
liderança — unindo experiência de operação industrial com Python, dados e
automação de processos.

- LinkedIn: em breve
- GitHub: https://github.com/W4t-Dev

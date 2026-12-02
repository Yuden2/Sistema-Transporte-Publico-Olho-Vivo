# Guia rápido de execução e apresentação

## 1. Abrir o projeto no VS Code

1. No VS Code, selecione **File > Open Folder**.
2. Escolha a pasta principal `Sistema-Transporte-Publico-Olho-Vivo` (a pasta que contém `transporte.py`, `README.md` e `requirements.txt`).
3. No Explorer, confira se aparecem as pastas `data`, `documentacao`, `mapas`, `notebooks` e `testes`.
4. Instale as extensões **Python** e **Jupyter** da Microsoft, caso ainda não estejam instaladas.
5. Abra o terminal integrado: **Terminal > New Terminal**.

## 2. Preparar o ambiente (uma vez por computador)

No terminal do VS Code, execute:

```powershell
py -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
```

Se o PowerShell bloquear a ativação, execute os comandos de instalação sem ativar o ambiente, usando `.venv\Scripts\python.exe -m pip install -r requirements.txt`.

Depois selecione o interpretador `.venv` em **Ctrl+Shift+P > Python: Select Interpreter**.

## 3. Abrir o fluxograma

No Explorer, abra `documentacao/fluxograma_sistema.svg`. O VS Code pode mostrar o SVG como texto; nesse caso, clique com o botão direito no arquivo e escolha **Open in Default Browser**. A versão textual está em `documentacao/fluxograma.md`.

## 4. Executar o sistema

1. Abra `notebooks/sistema_recomendacao.ipynb`.
2. Selecione o kernel Python do ambiente `.venv`.
3. Execute as células na ordem, de cima para baixo.
4. Informe origem e destino dentro do município de São Paulo. Para endereços, use nomes completos; para coordenadas, use `latitude,longitude`.
5. Quando perguntado sobre o raio, pressione Enter para usar 500 metros.
6. Confira a linha, o sentido, o ponto de embarque, o desembarque e a lista de paradas.
7. O mapa gerado fica em `mapas/rota_recomendada.html`.

Para testar os componentes automaticamente, execute no terminal:

```powershell
python -m unittest discover -s testes -v
```

## 5. O que cada arquivo faz

- **`transporte.py`**: módulo principal. Carrega os dados GTFS, calcula distâncias, valida coordenadas, procura viagens diretas, conversa com a API Olho Vivo e monta o mapa.
- **`executar.py`**: alternativa para iniciar a busca pelo terminal, sem usar o notebook.
- **`notebooks/sistema_recomendacao.ipynb`**: roteiro interativo da demonstração, organizado em células e etapas.
- **`testes/test_sistema.py`**: testes automatizados para conferir funções importantes sem depender de uma consulta real à API.
- **`data/gtfs/gtfs_sptrans.zip`**: base estática GTFS da SPTrans, com linhas, viagens, paradas, horários e geometrias.
- **`documentacao/fluxograma_sistema.svg`**: desenho visual do fluxo do sistema.
- **`documentacao/fluxograma.md`**: descrição textual do mesmo fluxo.
- **`requirements.txt`**: lista de bibliotecas Python necessárias.
- **`.env.example`**: modelo de configuração do token. Deve ser copiado para `.env`; o token real nunca deve ser enviado ao GitHub.
- **`README.md`**: documentação de instalação, execução e limitações.

## 6. Como explicar o funcionamento ao professor

1. **Entrada:** o usuário informa origem e destino como endereços ou coordenadas.
2. **Geocodificação:** quando é informado um endereço, o Nominatim converte o texto em latitude e longitude. O usuário confere as opções encontradas.
3. **GTFS:** o sistema lê os arquivos estáticos da SPTrans: rotas, viagens, paradas, horários e formas geográficas.
4. **Paradas próximas:** a função Haversine calcula a distância entre os pontos informados e as paradas. O raio padrão é 500 metros.
5. **Viagem direta:** o sistema cruza os horários de parada e mantém apenas viagens com o mesmo `trip_id`, em que o embarque ocorre antes do desembarque. Por isso, não sugere baldeações.
6. **API Olho Vivo:** opcionalmente, o sistema autentica com o token do usuário, procura o letreiro da linha e confirma a variante usando a proximidade da parada oficial ao embarque. Só mostra previsão e posição quando a API retorna esses dados.
7. **Mapa:** o Folium desenha os pontos e usa a geometria do `shapes.txt` para representar o trecho da viagem quando há shape disponível.
8. **Testes:** os testes verificam cálculos, carregamento do GTFS, busca direta, mapa e comportamento da integração simulada.

## 7. Limites importantes para explicar com transparência

- GTFS é uma base estática; não representa sozinho a situação atual dos ônibus.
- Previsão e posição dependem de token válido, internet e disponibilidade da API Olho Vivo.
- Se a API não retornar previsão, o sistema deve informar indisponibilidade, sem inventar horários.
- A busca considera somente viagens diretas, sem baldeação.
- A distância de caminhada é estimada em linha reta; não é um cálculo de rota pelas calçadas.
- A área de cobertura desta versão é o município de São Paulo.

## 8. Checklist antes da apresentação

- [ ] Abrir a pasta principal do projeto no VS Code.
- [ ] Confirmar que o interpretador Python correto está selecionado.
- [ ] Executar os testes automatizados.
- [ ] Abrir o fluxograma SVG.
- [ ] Executar o notebook inteiro na ordem.
- [ ] Conferir se o mapa HTML foi criado.
- [ ] Se usar a API, confirmar que o arquivo `.env` contém um token válido e privado.

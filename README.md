# Sistema de recomendação de transporte público

Projeto acadêmico em Python para localizar uma viagem direta de ônibus na cidade de São Paulo. A busca utiliza a base GTFS da SPTrans. A API Olho Vivo é consultada separadamente para informações operacionais, quando há token válido e dados disponíveis.

## Estrutura

```text
Sistema-Transporte-Publico-Olho-Vivo/
├── data/gtfs/gtfs_sptrans.zip
├── notebooks/sistema_recomendacao.ipynb
├── documentacao/
│   ├── fluxograma.md
│   └── fluxograma_sistema.svg
├── mapas/
├── testes/test_sistema.py
├── transporte.py
├── executar.py
├── requirements.txt
├── .env.example
├── .gitignore
└── README.md
```


## Abrir no VS Code e preparar a apresentação

Abra a pasta principal no VS Code. O arquivo `ABRIR_PROJETO.bat` pode abrir essa pasta diretamente no editor quando o comando `code` estiver disponível. As tarefas de instalação, testes e abertura do notebook estão em `.vscode/tasks.json`.

Consulte o [Guia de execução e apresentação](GUIA_APRESENTACAO.md) para instruções passo a passo, localização do fluxograma, explicação dos arquivos e roteiro para explicar o sistema.

## Requisitos

- Python 3.10 ou superior.
- Conexão com a internet para geocodificação e consultas à API.
- Jupyter Notebook, instalado pelas dependências do projeto.

## Instalação no Windows

Abra o terminal na pasta principal do projeto e execute:

```powershell
py -m venv .venv
.venv\Scripts\activate
python -m pip install --upgrade pip
pip install -r requirements.txt
```

Para iniciar o Jupyter:

```powershell
jupyter notebook
```

Abra `notebooks/sistema_recomendacao.ipynb` e execute as células na ordem, de cima para baixo. O notebook usa o módulo `transporte.py` e salva o mapa da consulta em `mapas/rota_recomendada.html`. Há também um exemplo pronto em [`mapas/exemplo_rota_gtfs.html`](mapas/exemplo_rota_gtfs.html), gerado com um trecho real do shape GTFS para facilitar a análise do professor.

Também é possível executar pelo terminal:

```powershell
python executar.py
```

## Como funciona

O sistema recebe origem e destino por coordenadas. A função `geocodificar()` permite pesquisar endereços e retornar coordenadas para conferência. O sistema procura paradas próximas dentro do raio configurado e verifica se existe uma mesma viagem GTFS que passe primeiro pelo embarque e depois pelo desembarque. Não são montadas opções com baldeação.

A seleção considera a distância estimada de caminhada e a quantidade de paradas. O mapa Folium apresenta origem, destino, embarque, desembarque e paradas intermediárias. O traçado do ônibus vem de `shapes.txt`; se não houver geometria compatível, o sistema informa a limitação em vez de desenhar um trajeto fictício.

As distâncias de caminhada são estimativas em linha reta, não rotas reais pelas calçadas.

## Fluxograma

O fluxograma do processo está disponível em SVG na pasta `documentacao` e pode ser aberto diretamente pelo navegador ou pelo GitHub:

![Fluxograma do sistema](documentacao/fluxograma_sistema.svg)

## API Olho Vivo

A busca GTFS e a geração do mapa funcionam sem token. Para consultar dados em tempo real:

1. Copie `.env.example` e renomeie a cópia para `.env`.
2. Preencha `SPTRANS_TOKEN` com um token pessoal válido da SPTrans.
3. Não publique nem compartilhe o arquivo `.env`.

A previsão e a posição dependem de autenticação, disponibilidade do serviço e correspondência entre os códigos de linha e parada. Se não houver retorno compatível, o sistema informa que a previsão está indisponível. Não se deve apresentar horário programado do GTFS como previsão em tempo real.

Documentação oficial: https://www.sptrans.com.br/desenvolvedores/api-do-olho-vivo-guia-de-referencia/

## Testes

Execute:

```powershell
python -m unittest discover -s testes -v
```

Os testes automatizados verificam o carregamento da base, cálculos de distância, validação de coordenadas, busca de paradas, ordem de embarque/desembarque, geração do mapa e ausência de token. Execute o comando acima no ambiente local. A autenticação real e as previsões da API dependem de um token válido e não são cobertas pelos testes offline.

## Limites do projeto

- A base GTFS incluída corresponde à rede municipal de São Paulo.
- A busca procura apenas viagens diretas, sem integração ou baldeação.
- A geocodificação depende de serviço externo; coordenadas podem ser informadas manualmente.
- A API Olho Vivo pode não fornecer previsão para todas as paradas.
- Horários GTFS são dados estáticos e não representam a posição atual dos ônibus.

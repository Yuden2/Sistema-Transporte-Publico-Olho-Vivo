# Sistema de recomendação de transporte público

Projeto acadêmico desenvolvido em Python para procurar uma viagem direta de ônibus na cidade de São Paulo. A busca utiliza a base GTFS da SPTrans. A API Olho Vivo é consultada separadamente para obter informações operacionais, quando há token válido e dados disponíveis.

## Arquivos do projeto

- `notebooks/sistema_recomendacao.ipynb`: notebook principal.
- `dados/gtfs_sptrans.zip`: base GTFS utilizada na análise.
- `mapas/`: local onde o notebook salva o mapa em HTML.
- `requirements.txt`: dependências do projeto.
- `.env.example`: modelo para configurar o token da API.
- `documentacao/fluxograma.md`: descrição do fluxo do sistema.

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

Abra `notebooks/sistema_recomendacao.ipynb` e execute as células na ordem, de cima para baixo. Não é necessário instalar extensões adicionais do VS Code.

## Configuração da API

A pesquisa pela base GTFS não depende do token. Para consultar os dados da Olho Vivo:

1. Faça uma cópia de `.env.example` com o nome `.env`.
2. Informe o token recebido no portal de desenvolvedores da SPTrans.
3. Não compartilhe nem envie o arquivo `.env` ao GitHub.

Exemplo do conteúdo do arquivo local:

```text
SPTRANS_TOKEN=SEU_TOKEN
```

Sem token, ou se a API estiver indisponível, a pesquisa GTFS ainda pode ser executada. Nesse caso, previsão e posição de veículos não são apresentadas como se fossem dados reais.

## Como a busca funciona

O sistema recebe origem e destino por endereço ou coordenadas, procura paradas próximas dentro do raio configurado e verifica se existe uma mesma viagem GTFS que passe primeiro pelo embarque e depois pelo desembarque. A busca considera viagens de ônibus e não monta itinerários com baldeação.

Quando encontra uma opção, o sistema apresenta a linha, as paradas de embarque e desembarque e as paradas intermediárias. O traçado do ônibus é obtido de `shapes.txt`; se não houver geometria compatível, o sistema deve informar essa limitação em vez de desenhar uma linha fictícia.

As distâncias de caminhada são estimativas em linha reta. Elas não representam o caminho real pelas calçadas.

## GTFS e tempo real

A base GTFS contém informações estáticas da programação. Ela não confirma que um ônibus está circulando naquele momento e não fornece previsão em tempo real. Essas informações dependem de consulta válida à API Olho Vivo.

A disponibilidade de previsões depende também de a parada da viagem encontrada ter correspondência com os códigos aceitos pela API. Quando essa correspondência não existe, a previsão fica indisponível, sem estimativa inventada.

## Limites geográficos

A base incluída corresponde ao sistema de transporte da cidade de São Paulo. Coordenadas de outros municípios, como Hortolândia, Sumaré ou Campinas, não devem ser tratadas como atendidas por essa base.

## Testes e conferência

Execute o notebook de cima para baixo. Os testes apresentados no notebook verificam funções locais com a base GTFS. A autenticação e a previsão reais exigem token válido e disponibilidade da API; não devem ser consideradas testadas apenas porque o notebook foi executado sem erros na parte GTFS.

## Referência

Documentação oficial da API Olho Vivo:  
https://www.sptrans.com.br/desenvolvedores/api-do-olho-vivo-guia-de-referencia/

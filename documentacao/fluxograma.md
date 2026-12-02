# Fluxo do sistema

O processo começa com a preparação do ambiente e a leitura da base GTFS. Em seguida, o usuário informa a origem e o destino por endereço ou coordenadas.

1. Validar os dados informados e verificar se os locais estão dentro da área coberta pela base.
2. Localizar as paradas próximas de cada ponto, respeitando o raio configurado.
3. Cruzar as paradas com as viagens e linhas do GTFS.
4. Manter apenas as viagens de ônibus em que o embarque ocorre antes do desembarque, na mesma viagem. Não são consideradas baldeações.
5. Se não houver uma opção direta, informar que a busca não encontrou uma viagem compatível.
6. Se houver opção, selecionar e apresentar a linha, o sentido, as paradas e o trecho correspondente do arquivo `shapes.txt`, quando disponível.
7. Consultar a API Olho Vivo para obter previsão e posição dos veículos, se houver token válido e dados correspondentes.
8. Gerar o mapa interativo e apresentar o resultado.

## Separação das fontes

- **GTFS:** linhas, viagens, paradas, sequência de paradas e geometria programada.
- **API Olho Vivo:** informações operacionais, previsões e posições disponibilizadas em tempo real.
- **Geocodificação:** conversão de endereços em coordenadas. Se o serviço não responder, o usuário pode informar as coordenadas manualmente.

A falta de resposta da API não deve apagar uma recomendação encontrada no GTFS. O sistema deve indicar que a parte em tempo real não está disponível.

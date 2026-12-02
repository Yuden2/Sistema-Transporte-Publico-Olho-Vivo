from pathlib import Path
from dotenv import load_dotenv
from transporte import carregar_gtfs, viagens_diretas, criar_mapa, ProjetoError

load_dotenv(Path(__file__).resolve().parent / ".env")

def ler_ponto(titulo, padrao):
    print(f"\n{titulo} — pressione ENTER para usar o exemplo")
    valor = input(f"Latitude,longitude [{padrao[0]},{padrao[1]}]: ").strip()
    if not valor:
        return padrao
    try:
        latitude, longitude = valor.replace(" ", "").split(",")
        return float(latitude), float(longitude)
    except (ValueError, TypeError):
        raise ProjetoError("Digite as coordenadas no formato latitude,longitude.")

if __name__ == "__main__":
    try:
        origem = ler_ponto("ORIGEM", (-23.55052, -46.63331))
        destino = ler_ponto("DESTINO", (-23.56160, -46.65590))
        raio = int(input("\nRaio em metros [500]: ").strip() or "500")
        gtfs = carregar_gtfs()
        opcoes, _, _ = viagens_diretas(gtfs, origem, destino, raio)
        if not opcoes:
            print("\nNão foi encontrada viagem direta para esses locais e parâmetros.")
        else:
            resultado = opcoes[0]
            print("\nMELHOR OPÇÃO ENCONTRADA")
            print("Linha:", resultado["linha"], "—", resultado["nome_linha"])
            print("Sentido:", resultado["sentido"])
            print("Embarque:", resultado["embarque"]["nome"])
            print("Desembarque:", resultado["desembarque"]["nome"])
            print("Paradas no trecho:", resultado["qtd_paradas"])
            mapa, caminho = criar_mapa(gtfs, resultado, origem, destino)
            print("\nMapa salvo em:", caminho)
    except (ProjetoError, ValueError) as erro:
        print("\nATENÇÃO:", erro)

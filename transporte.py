from __future__ import annotations
import math, os, zipfile
from pathlib import Path
from datetime import date
import pandas as pd
import requests

ROOT = Path(__file__).resolve().parent
GTFS_ZIP = ROOT / "data" / "gtfs" / "gtfs_sptrans.zip"
MAP_DIR = ROOT / "mapas"

class ProjetoError(Exception):
    pass

def haversine(lat1, lon1, lat2, lon2):
    raio = 6371000
    p1, p2 = math.radians(float(lat1)), math.radians(float(lat2))
    dp = math.radians(float(lat2)-float(lat1))
    dl = math.radians(float(lon2)-float(lon1))
    a = math.sin(dp/2)**2 + math.cos(p1)*math.cos(p2)*math.sin(dl/2)**2
    return 2*raio*math.asin(math.sqrt(a))

def validar_coordenadas(lat, lon):
    try:
        lat, lon = float(lat), float(lon)
    except (TypeError, ValueError):
        raise ProjetoError("Latitude e longitude precisam ser números.")
    if not (-90 <= lat <= 90 and -180 <= lon <= 180):
        raise ProjetoError("Coordenadas fora dos limites válidos.")
    if not (-24.15 <= lat <= -23.30 and -46.85 <= lon <= -46.35):
        raise ProjetoError("Local fora da área aproximada de cobertura deste projeto (município de São Paulo).")
    return lat, lon

def carregar_gtfs(arquivo=GTFS_ZIP):
    if not Path(arquivo).exists():
        raise ProjetoError(f"Arquivo GTFS não encontrado: {arquivo}")
    obrigatorios = {
        "routes.txt": ["route_id", "route_short_name", "route_long_name"],
        "trips.txt": ["route_id", "service_id", "trip_id", "direction_id", "shape_id"],
        "stops.txt": ["stop_id", "stop_name", "stop_lat", "stop_lon"],
        "stop_times.txt": ["trip_id", "arrival_time", "departure_time", "stop_id", "stop_sequence"],
        "shapes.txt": ["shape_id", "shape_pt_lat", "shape_pt_lon", "shape_pt_sequence"],
        "calendar.txt": ["service_id", "monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday", "start_date", "end_date"]
    }
    try:
        with zipfile.ZipFile(arquivo) as pacote:
            nomes = {Path(n).name: n for n in pacote.namelist()}
            dados = {}
            for nome, colunas in obrigatorios.items():
                if nome not in nomes:
                    raise ProjetoError(f"GTFS incompleto: falta {nome}.")
                tabela = pd.read_csv(pacote.open(nomes[nome]), dtype=str, encoding="utf-8-sig")
                faltantes = set(colunas) - set(tabela.columns)
                if faltantes:
                    raise ProjetoError(f"{nome}: colunas ausentes {sorted(faltantes)}")
                dados[nome] = tabela
    except zipfile.BadZipFile:
        raise ProjetoError("O arquivo GTFS não é um ZIP válido.")
    for coluna in ["stop_lat", "stop_lon"]:
        dados["stops.txt"][coluna] = pd.to_numeric(dados["stops.txt"][coluna], errors="coerce")
    dados["stop_times.txt"]["stop_sequence"] = pd.to_numeric(dados["stop_times.txt"]["stop_sequence"], errors="coerce")
    for coluna in ["shape_pt_lat", "shape_pt_lon", "shape_pt_sequence"]:
        dados["shapes.txt"][coluna] = pd.to_numeric(dados["shapes.txt"][coluna], errors="coerce")
    dados["trips.txt"]["direction_id"] = dados["trips.txt"]["direction_id"].fillna("")
    if dados["stops.txt"][["stop_lat", "stop_lon"]].dropna().empty:
        raise ProjetoError("GTFS não contém coordenadas válidas de paradas.")
    return dados

def paradas_proximas(stops, coordenada, raio=500):
    latitude, longitude = validar_coordenadas(*coordenada)
    if not 1 <= int(raio) <= 1000:
        raise ProjetoError("O raio deve estar entre 1 e 1.000 metros.")
    resultado = stops.dropna(subset=["stop_lat", "stop_lon"]).copy()
    resultado["distancia_m"] = resultado.apply(
        lambda p: haversine(latitude, longitude, p.stop_lat, p.stop_lon), axis=1
    )
    return resultado[resultado.distancia_m <= int(raio)].sort_values("distancia_m")

def viagens_diretas(gtfs, origem, destino, raio=500, limite=10):
    paradas = gtfs["stops.txt"]
    proximas_origem = paradas_proximas(paradas, origem, raio)
    proximas_destino = paradas_proximas(paradas, destino, raio)
    if proximas_origem.empty:
        raise ProjetoError("Nenhuma parada encontrada próxima da origem dentro do raio escolhido.")
    if proximas_destino.empty:
        raise ProjetoError("Nenhuma parada encontrada próxima do destino dentro do raio escolhido.")
    horarios = gtfs["stop_times.txt"]
    embarques = horarios[horarios.stop_id.isin(proximas_origem.stop_id)].merge(
        proximas_origem[["stop_id", "stop_name", "stop_lat", "stop_lon", "distancia_m"]], on="stop_id"
    )
    desembarques = horarios[horarios.stop_id.isin(proximas_destino.stop_id)].merge(
        proximas_destino[["stop_id", "stop_name", "stop_lat", "stop_lon", "distancia_m"]], on="stop_id"
    )
    pares = embarques.merge(desembarques, on="trip_id", suffixes=("_embarque", "_desembarque"))
    pares = pares[pares.stop_sequence_embarque < pares.stop_sequence_desembarque].copy()
    if pares.empty:
        return [], proximas_origem, proximas_destino
    pares["caminhada_total_m"] = pares.distancia_m_embarque + pares.distancia_m_desembarque
    pares["qtd_paradas"] = pares.stop_sequence_desembarque - pares.stop_sequence_embarque + 1
    pares = pares.merge(gtfs["trips.txt"], on="trip_id").merge(gtfs["routes.txt"], on="route_id", how="left")
    if "route_type" in pares.columns:
        pares = pares[pares.route_type.astype(str) == "3"]
    hoje = date.today()
    coluna_dia = ["monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday"][hoje.weekday()]
    calendario = gtfs["calendar.txt"].copy()
    calendario["inicio"] = pd.to_datetime(calendario.start_date, format="%Y%m%d", errors="coerce")
    calendario["fim"] = pd.to_datetime(calendario.end_date, format="%Y%m%d", errors="coerce")
    ativos = set(calendario[
        (calendario[coluna_dia].astype(str) == "1") &
        (calendario.inicio <= pd.Timestamp(hoje)) &
        (calendario.fim >= pd.Timestamp(hoje))
    ].service_id)
    # Sem serviço ativo no calendário para a data consultada, não há viagem válida.
    pares = pares[pares.service_id.isin(ativos)]
    pares = pares.sort_values(["caminhada_total_m", "qtd_paradas"]).drop_duplicates(
        ["trip_id", "stop_id_embarque", "stop_id_desembarque"]
    )
    resultados = []
    for _, item in pares.head(limite).iterrows():
        trecho = horarios[
            (horarios.trip_id == item.trip_id) &
            (horarios.stop_sequence >= item.stop_sequence_embarque) &
            (horarios.stop_sequence <= item.stop_sequence_desembarque)
        ].sort_values("stop_sequence").merge(paradas, on="stop_id", how="left")
        resultados.append({
            "trip_id": item.trip_id, "route_id": item.route_id,
            "linha": item.route_short_name, "nome_linha": item.route_long_name,
            "sentido": item.get("trip_headsign", "") or ("Ida" if str(item.direction_id) == "0" else "Volta"),
            "direction_id": item.direction_id, "shape_id": item.shape_id,
            "embarque": {"id": item.stop_id_embarque, "nome": item.stop_name_embarque,
                "lat": float(item.stop_lat_embarque), "lon": float(item.stop_lon_embarque),
                "distancia_m": float(item.distancia_m_embarque), "sequencia": int(item.stop_sequence_embarque)},
            "desembarque": {"id": item.stop_id_desembarque, "nome": item.stop_name_desembarque,
                "lat": float(item.stop_lat_desembarque), "lon": float(item.stop_lon_desembarque),
                "distancia_m": float(item.distancia_m_desembarque), "sequencia": int(item.stop_sequence_desembarque)},
            "caminhada_total_m": float(item.caminhada_total_m), "qtd_paradas": int(item.qtd_paradas),
            "paradas": trecho[["stop_id", "stop_name", "stop_lat", "stop_lon", "stop_sequence", "arrival_time", "departure_time"]].to_dict("records")
        })
    return resultados, proximas_origem, proximas_destino

def geocodificar(endereco):
    if not endereco.strip():
        raise ProjetoError("Digite um endereço para pesquisar.")
    try:
        resposta = requests.get(
            "https://nominatim.openstreetmap.org/search",
            params={"q": endereco + ", São Paulo, Brasil", "format": "jsonv2", "limit": 5, "countrycodes": "br"},
            headers={"User-Agent": "ProjetoAcademicoOlhoVivo/1.0"}, timeout=12
        )
        resposta.raise_for_status()
        itens = resposta.json()
    except requests.RequestException as erro:
        raise ProjetoError(f"Não foi possível consultar o serviço de endereços: {erro}")
    if not itens:
        raise ProjetoError("Endereço não encontrado. Tente outro nome ou informe coordenadas.")
    return [{"nome": x["display_name"], "lat": float(x["lat"]), "lon": float(x["lon"])} for x in itens]

class OlhoVivo:
    BASE = "https://api.olhovivo.sptrans.com.br/v2.1"
    def __init__(self, token=None, timeout=12):
        self.token = token or os.getenv("SPTRANS_TOKEN", "")
        self.timeout = timeout
        self.session = requests.Session()
        self.autenticado = False
    def autenticar(self):
        if not self.token:
            raise ProjetoError("Token SPTRANS_TOKEN não configurado. A recomendação GTFS continua funcionando sem ele.")
        try:
            resposta = self.session.post(self.BASE + "/Login/Autenticar", params={"token": self.token}, timeout=self.timeout)
            resposta.raise_for_status()
            ok = resposta.json() if "json" in resposta.headers.get("content-type", "").lower() else resposta.text.strip().lower() == "true"
            if ok is not True:
                raise ProjetoError("A SPTrans não aceitou o token informado.")
            self.autenticado = True
            return True
        except requests.RequestException as erro:
            raise ProjetoError(f"Falha ao autenticar na Olho Vivo: {erro}")
    def get(self, caminho, parametros=None):
        if not self.autenticado:
            self.autenticar()
        try:
            resposta = self.session.get(self.BASE + caminho, params=parametros or {}, timeout=self.timeout)
            resposta.raise_for_status()
            return resposta.json()
        except (requests.RequestException, ValueError) as erro:
            raise ProjetoError(f"Falha na consulta Olho Vivo ({caminho}): {erro}")
    def buscar_linha(self, termo):
        return self.get("/Linha/Buscar", {"termosBusca": termo})
    def paradas_da_linha(self, codigo):
        return self.get("/Parada/BuscarParadasPorLinha", {"codigoLinha": codigo})
    def previsao(self, codigo_parada, codigo_linha):
        return self.get("/Previsao", {"codigoParada": codigo_parada, "codigoLinha": codigo_linha})
    def posicoes(self, codigo_linha):
        return self.get("/Posicao/Linha", {"codigoLinha": codigo_linha})

def criar_mapa(gtfs, resultado, origem, destino, arquivo=None, veiculos=None):
    try:
        import folium
    except ImportError:
        raise ProjetoError("Folium não instalado. Execute: pip install -r requirements.txt")
    if not resultado:
        raise ProjetoError("Não há viagem direta para desenhar no mapa.")
    centro = [(origem[0] + destino[0]) / 2, (origem[1] + destino[1]) / 2]
    mapa = folium.Map(location=centro, zoom_start=13, control_scale=True)
    def marcador(coordenada, nome, cor, icone):
        folium.Marker(coordenada, popup=nome, icon=folium.Icon(color=cor, icon=icone, prefix="fa")).add_to(mapa)
    marcador(origem, "Origem informada", "green", "play")
    marcador(destino, "Destino informado", "red", "flag")
    marcador([resultado["embarque"]["lat"], resultado["embarque"]["lon"]], "Embarque: " + resultado["embarque"]["nome"], "blue", "sign-in-alt")
    marcador([resultado["desembarque"]["lat"], resultado["desembarque"]["lon"]], "Desembarque: " + resultado["desembarque"]["nome"], "orange", "sign-out-alt")
    for parada in resultado["paradas"]:
        if parada["stop_id"] not in (resultado["embarque"]["id"], resultado["desembarque"]["id"]):
            folium.CircleMarker(
                [float(parada["stop_lat"]), float(parada["stop_lon"])],
                radius=4, color="purple", fill=True, popup="Parada: " + str(parada["stop_name"])
            ).add_to(mapa)
    formas = gtfs["shapes.txt"]
    forma = formas[formas.shape_id.astype(str) == str(resultado["shape_id"])].sort_values("shape_pt_sequence")
    if not forma.empty:
        pontos = forma[["shape_pt_lat", "shape_pt_lon"]].dropna().values.tolist()
        embarque = [resultado["embarque"]["lat"], resultado["embarque"]["lon"]]
        desembarque = [resultado["desembarque"]["lat"], resultado["desembarque"]["lon"]]
        inicio = min(range(len(pontos)), key=lambda i: haversine(*embarque, *pontos[i]))
        fim = min(range(len(pontos)), key=lambda i: haversine(*desembarque, *pontos[i]))
        trecho = pontos[inicio:fim+1] if inicio <= fim else list(reversed(pontos[fim:inicio+1]))
        if len(trecho) >= 2:
            folium.PolyLine(trecho, color="#1769aa", weight=5, opacity=.85,
                tooltip="Trecho do shape GTFS " + str(resultado["shape_id"])).add_to(mapa)
        else:
            folium.Marker(centro, popup="Não foi possível recortar o shape com segurança.").add_to(mapa)
    else:
        folium.Marker(centro, popup="Traçado exato indisponível: shape não encontrado.").add_to(mapa)
    for veiculo in veiculos or []:
        try:
            marcador([float(veiculo["py"]), float(veiculo["px"])], "Veículo " + str(veiculo.get("p", "")), "cadetblue", "bus")
        except (KeyError, TypeError, ValueError):
            pass
    folium.LayerControl().add_to(mapa)
    mapa.fit_bounds([
        [origem[0], origem[1]], [destino[0], destino[1]],
        [resultado["embarque"]["lat"], resultado["embarque"]["lon"]],
        [resultado["desembarque"]["lat"], resultado["desembarque"]["lon"]]
    ])
    destino_arquivo = Path(arquivo or MAP_DIR / "rota_recomendada.html")
    destino_arquivo.parent.mkdir(parents=True, exist_ok=True)
    mapa.save(str(destino_arquivo))
    return mapa, destino_arquivo

def demonstracao():
    gtfs = carregar_gtfs()
    origem = (-23.55052, -46.63331)
    destino = (-23.56160, -46.65590)
    resultados, _, _ = viagens_diretas(gtfs, origem, destino, 500)
    if not resultados:
        raise ProjetoError("O exemplo padrão não encontrou viagem direta nesta versão do GTFS.")
    mapa, caminho = criar_mapa(gtfs, resultados[0], origem, destino)
    return resultados[0], caminho

def enriquecer_com_api(resultado, cliente):
    saida = {
        "api_status": "indisponível",
        "previsao": "Previsão de chegada indisponível no momento.",
        "veiculos": [],
        "veiculos_posicao": [],
        "referencia": None,
        "motivo": None,
    }
    try:
        # No GTFS, route_short_name pode conter o sufixo da variante (ex.: 805L-10).
        # Na Olho Vivo, a busca deve começar pelo letreiro-base (ex.: 805L).
        letreiro_gtfs = str(resultado.get("linha", "")).strip()
        letreiro_base = letreiro_gtfs.split("-")[0].strip()
        if not letreiro_base:
            raise ProjetoError("A viagem selecionada não possui letreiro GTFS.")

        linhas = cliente.buscar_linha(letreiro_base)
        if not isinstance(linhas, list):
            raise ProjetoError("Formato inesperado na busca de linhas da Olho Vivo.")
        if not linhas:
            # Segunda tentativa: alguns cadastros podem responder à busca pelo letreiro completo.
            linhas = cliente.buscar_linha(letreiro_gtfs)
        if not isinstance(linhas, list):
            raise ProjetoError("Formato inesperado na busca de linhas da Olho Vivo.")

        candidatos = [
            item for item in linhas
            if str(item.get("lt", "")).strip().casefold() == letreiro_base.casefold()
            and item.get("cl") is not None
        ]
        if not candidatos:
            letreiros = sorted({
                str(item.get("lt", "")).strip()
                for item in linhas if item.get("lt")
            })
            detalhe = ", ".join(letreiros[:8]) if letreiros else "nenhuma linha retornada"
            raise ProjetoError(
                f"A Olho Vivo não retornou o letreiro-base {letreiro_base}. "
                f"Letreiros encontrados na busca: {detalhe}."
            )

        alvo = resultado["embarque"]
        melhor = None
        # Quando há mais de uma variante do mesmo letreiro, identifica a linha
        # pela parada oficial mais próxima do ponto de embarque GTFS.
        for candidata in candidatos:
            paradas_candidata = cliente.paradas_da_linha(candidata["cl"])
            if not isinstance(paradas_candidata, list):
                continue
            for parada_candidata in paradas_candidata:
                try:
                    distancia = haversine(
                        alvo["lat"], alvo["lon"],
                        float(parada_candidata.get("py")),
                        float(parada_candidata.get("px")),
                    )
                except (TypeError, ValueError):
                    continue
                if melhor is None or distancia < melhor[0]:
                    melhor = (distancia, candidata, parada_candidata)

        if melhor is None or melhor[0] > 500:
            distancia_txt = "sem coordenadas de parada compatíveis" if melhor is None else f"parada mais próxima a {melhor[0]:.0f} m"
            raise ProjetoError(
                f"A linha {letreiro_base} foi localizada, mas não foi possível confirmar "
                f"a variante pelo embarque GTFS ({distancia_txt})."
            )

        distancia, linha, parada = melhor
        codigo_linha = linha.get("cl")
        codigo_parada = parada.get("cp")
        if not codigo_linha or not codigo_parada:
            raise ProjetoError("A linha ou a parada correspondente não possui código oficial.")

        previsao = cliente.previsao(codigo_parada, codigo_linha)
        saida["referencia"] = previsao.get("hr") if isinstance(previsao, dict) else None
        dados_parada = previsao.get("p", {}) if isinstance(previsao, dict) else {}
        linhas_previsao = dados_parada.get("l", []) if isinstance(dados_parada, dict) else []
        linha_previsao = next(
            (x for x in linhas_previsao if str(x.get("cl")) == str(codigo_linha)),
            None,
        )
        veiculos = linha_previsao.get("vs", []) if linha_previsao else []
        if veiculos:
            horarios = [v.get("t") for v in veiculos if v.get("t")]
            if horarios:
                saida["previsao"] = "Previsão informada pela Olho Vivo: " + ", ".join(horarios)
            saida["veiculos"] = veiculos

        try:
            posicoes = cliente.posicoes(codigo_linha)
            saida["veiculos_posicao"] = posicoes.get("vs", []) if isinstance(posicoes, dict) else []
        except ProjetoError:
            # A previsão pode estar disponível mesmo se a posição falhar.
            saida["veiculos_posicao"] = []

        saida["api_status"] = "consultada"
        saida["linha_api"] = linha
        saida["parada_api"] = parada
        saida["distancia_parada_api_m"] = round(distancia, 1)
        if not veiculos:
            saida["previsao"] = "Linha e parada confirmadas na Olho Vivo, mas não há previsão de chegada retornada neste momento."
    except ProjetoError as erro:
        saida["motivo"] = str(erro)
    return saida

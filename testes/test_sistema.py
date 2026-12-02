import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from transporte import ProjetoError, OlhoVivo, carregar_gtfs, haversine, validar_coordenadas, paradas_proximas, viagens_diretas, criar_mapa, enriquecer_com_api

class TesteSistema(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.gtfs = carregar_gtfs()

    def test_gtfs_carrega_tabelas(self):
        for nome in ["routes.txt", "trips.txt", "stops.txt", "stop_times.txt", "shapes.txt", "calendar.txt"]:
            self.assertGreater(len(self.gtfs[nome]), 0)

    def test_haversine(self):
        self.assertAlmostEqual(haversine(0, 0, 0, 1), 111194, delta=150)

    def test_validacao(self):
        with self.assertRaises(ProjetoError):
            validar_coordenadas(200, 0)
        with self.assertRaises(ProjetoError):
            validar_coordenadas(-22.0, -46.6)

    def test_paradas_proximas_reais(self):
        paradas = paradas_proximas(self.gtfs["stops.txt"], (-23.55052, -46.63331), 500)
        self.assertGreater(len(paradas), 0)
        self.assertTrue((paradas.distancia_m <= 500).all())

    def test_viagem_direta_real_gtfs(self):
        opcoes, _, _ = viagens_diretas(self.gtfs, (-23.55052, -46.63331), (-23.56160, -46.65590), 500)
        self.assertGreater(len(opcoes), 0)
        self.assertLess(opcoes[0]["embarque"]["sequencia"], opcoes[0]["desembarque"]["sequencia"])
        self.assertEqual(opcoes[0]["linha"], "805L-10")

    def test_mapa_html(self):
        opcoes, _, _ = viagens_diretas(self.gtfs, (-23.55052, -46.63331), (-23.56160, -46.65590), 500)
        caminho = Path(__file__).resolve().parents[1] / "mapas" / "teste.html"
        _, arquivo = criar_mapa(self.gtfs, opcoes[0], (-23.55052, -46.63331), (-23.56160, -46.65590), caminho)
        self.assertTrue(arquivo.exists())
        self.assertIn("html", arquivo.read_text(encoding="utf-8").lower())

    def test_api_sem_token_nao_finge_autenticacao(self):
        with self.assertRaises(ProjetoError):
            OlhoVivo(token="").autenticar()


    def test_api_busca_pelo_letreiro_base_e_confirma_parada(self):
        class APIFalsa:
            def __init__(self):
                self.termos = []
            def buscar_linha(self, termo):
                self.termos.append(termo)
                return [
                    {"lt": "805L", "tl": 1, "cl": 111},
                    {"lt": "805L", "tl": 10, "cl": 123},
                ]
            def paradas_da_linha(self, codigo):
                if codigo == 111:
                    return [{"cp": 51, "py": -23.60, "px": -46.70}]
                return [{"cp": 55, "py": -23.55, "px": -46.63}]
            def previsao(self, parada, linha):
                return {"hr": "12:00", "p": {"l": [{"cl": linha, "vs": []}]}}
            def posicoes(self, linha):
                return {"vs": []}

        cliente = APIFalsa()
        resultado = {
            "linha": "805L-10",
            "embarque": {"lat": -23.55, "lon": -46.63}
        }
        dados = enriquecer_com_api(resultado, cliente)
        self.assertEqual(cliente.termos[0], "805L")
        self.assertEqual(dados["api_status"], "consultada")
        self.assertEqual(dados["linha_api"]["cl"], 123)
        self.assertEqual(dados["parada_api"]["cp"], 55)

    def test_api_interpreta_resposta_documentada(self):
        class APIFalsa:
            def buscar_linha(self, termo):
                return [{"lt": "805L", "tl": 10, "cl": 123}]
            def paradas_da_linha(self, codigo):
                return [{"cp": 55, "py": -23.55, "px": -46.63}]
            def previsao(self, parada, linha):
                return {"hr": "12:00", "p": {"l": [
                    {"cl": 123, "vs": [{"p": "1234", "t": "12:05", "py": -23.55, "px": -46.63}]}
                ]}}
            def posicoes(self, linha):
                return {"vs": [{"p": "1234", "py": -23.55, "px": -46.63}]}

        resultado = {
            "linha": "805L-10",
            "embarque": {"lat": -23.55, "lon": -46.63}
        }
        dados = enriquecer_com_api(resultado, APIFalsa())
        self.assertEqual(dados["api_status"], "consultada")
        self.assertIn("12:05", dados["previsao"])
        self.assertEqual(len(dados["veiculos_posicao"]), 1)

if __name__ == "__main__":
    unittest.main(verbosity=2)

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from transporte import (
    ProjetoError, OlhoVivo, carregar_gtfs, haversine, validar_coordenadas,
    paradas_proximas, viagens_diretas, criar_mapa
)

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
        opcoes, _, _ = viagens_diretas(
            self.gtfs, (-23.55052, -46.63331), (-23.56160, -46.65590), 500
        )
        self.assertGreater(len(opcoes), 0)
        self.assertLess(opcoes[0]["embarque"]["sequencia"], opcoes[0]["desembarque"]["sequencia"])
        self.assertEqual(opcoes[0]["linha"], "805L-10")

    def test_mapa_html(self):
        opcoes, _, _ = viagens_diretas(
            self.gtfs, (-23.55052, -46.63331), (-23.56160, -46.65590), 500
        )
        caminho = Path(__file__).resolve().parents[1] / "mapas" / "teste.html"
        _, arquivo = criar_mapa(self.gtfs, opcoes[0], (-23.55052, -46.63331), (-23.56160, -46.65590), caminho)
        self.assertTrue(arquivo.exists())
        self.assertIn("html", arquivo.read_text(encoding="utf-8").lower())

    def test_api_sem_token_nao_finge_autenticacao(self):
        with self.assertRaises(ProjetoError):
            OlhoVivo(token="").autenticar()

if __name__ == "__main__":
    unittest.main(verbosity=2)

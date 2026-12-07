"""Configuração central do projeto: caminhos e cache do FastF1.

Decisão técnica
---------------
O FastF1 tem dois níveis de cache:

1. cache de requisições HTTP (``requests-cache``), que evita baixar de novo
   a mesma resposta da API;
2. cache de dados já processados (arquivos ``.ff1pkl``), que evita refazer
   o processamento pesado da telemetria.

Os dois ficam em ``data/cache`` dentro do projeto, para que o cache acompanhe
o projeto e seja fácil de apagar. Essa pasta está no ``.gitignore``, porque
pode passar de vários GB.

Desde a versão 3.9 o FastF1 recomenda ``Cache.configure``.
``Cache.enable_cache`` está obsoleto.
"""

from __future__ import annotations

from pathlib import Path

import fastf1

# Raiz do projeto: .../motorsport-performance-lab
PROJECT_ROOT = Path(__file__).resolve().parents[2]
CACHE_DIR = PROJECT_ROOT / "data" / "cache"
FIGURES_DIR = PROJECT_ROOT / "outputs" / "figures"
TABLES_DIR = PROJECT_ROOT / "outputs" / "tables"

_cache_ready = False


def setup_cache(cache_dir: Path | str | None = None) -> Path:
    """Ativa o cache do FastF1 (pode ser chamada várias vezes sem problema).

    Args:
        cache_dir: pasta do cache. O padrão é ``data/cache`` do projeto.

    Returns:
        O caminho absoluto da pasta de cache em uso.
    """
    global _cache_ready
    path = Path(cache_dir) if cache_dir else CACHE_DIR
    path.mkdir(parents=True, exist_ok=True)
    if not _cache_ready or cache_dir is not None:
        fastf1.Cache.configure(cache_dir=str(path))
        _cache_ready = True
    return path.resolve()


def ensure_output_dirs() -> None:
    """Cria as pastas de saída (figuras e tabelas), se ainda não existirem."""
    FIGURES_DIR.mkdir(parents=True, exist_ok=True)
    TABLES_DIR.mkdir(parents=True, exist_ok=True)

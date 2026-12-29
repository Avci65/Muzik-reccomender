"""The pairing of the two demo catalogues: one number per song, whichever catalogue it was found in."""

from types import SimpleNamespace

import numpy as np

from scripts.build_turkish_catalog import pair_catalogues
from scripts.turkish_engine import name_key


def test_pairs_by_name_then_by_spotify_id():
    keys = [name_key("Tarkan", "Dudu"), name_key("Redd", "Dunya"), name_key("Duman", "Senden Daha Güzel")]
    engine = SimpleNamespace(
        keys=keys, index={k: i for i, k in enumerate(keys)}, by_spotify={"id-redd": 1},
        same=np.arange(3), turkish_artists={name_key("Tarkan", "x").split("|")[0]},
    )
    names = [
        ["Yesterday", "The Beatles", "id-b"],  # not Turkish
        ["Dudu", "Tarkan", ""],  # the same name
        ["Dünya (Live)", "Redd Band", "id-redd"],  # another name, the same Spotify id
        ["Simarik", "Tarkan", "id-s"],  # only the artist is known as Turkish
    ]
    main_of, pairs, artists = pair_catalogues(engine, names)
    assert main_of.tolist() == [1, 2, -1]
    assert pairs == [[1, 0], [2, 1]]
    assert artists == [3]

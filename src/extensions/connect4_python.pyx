# cython: language_level=3

from libc.stdint cimport uint64_t, int8_t, uint8_t
from libcpp cimport bool

cdef extern from "connect4_bridge.h":
    int connect4_init(int width, int height, const char* folder, bool no_mmap)
    int8_t connect4_probe(uint64_t player, uint64_t mask)
    void connect4_cleanup(int width, int height)
    bool connect4_is_legal_move(uint64_t player, uint64_t mask, uint8_t col)
    void connect4_play_column(uint64_t* player, uint64_t* mask, uint8_t col)
    uint64_t connect4_get_column_mask(uint8_t col)

class Connect4Probe:
    def __init__(self, int width=7, int height=6, str folder=".", bool no_mmap=False):
        self.width = width
        self.height = height
        res = connect4_init(width, height, folder.encode('utf-8'), no_mmap)
        if res != 0:
            raise RuntimeError(f"Failed to initialize Connect4 probe (error code {res})")

    def probe(self, uint64_t player, uint64_t mask):
        return connect4_probe(player, mask)

    def is_legal(self, uint64_t player, uint64_t mask, uint8_t col):
        return connect4_is_legal_move(player, mask, col)

    def play(self, uint64_t player, uint64_t mask, uint8_t col):
        cdef uint64_t p = player
        cdef uint64_t m = mask
        connect4_play_column(&p, &m, col)
        return p, m

    def get_column_mask(self, uint8_t col):
        return connect4_get_column_mask(col)

    def __del__(self):
        connect4_cleanup(self.width, self.height)

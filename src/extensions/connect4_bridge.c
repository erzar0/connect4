#include "connect4_bridge.h"
#include <unistd.h>
#include <string.h>
#include <stdlib.h>
#include <stdio.h>
#include <assert.h>

// Include the original C files from third-party
// Note: We need to make sure WIDTH/HEIGHT are defined if we want something other than 7x6.
#include "third-party/Connect4-Strong-Solver/src/connect4/probe/board.c"
#include "third-party/Connect4-Strong-Solver/src/connect4/probe/probing.c"

int connect4_init(int width, int height, const char* folder, bool no_mmap) {
    // Check if dimensions match compiled constants
    if (width != WIDTH || height != HEIGHT) {
        fprintf(stderr, "Error: Compiled for %dx%d, but requested %dx%d\n", WIDTH, HEIGHT, width, height);
        return -1;
    }

    if (chdir(folder) != 0) {
        perror("Error changing to folder");
        return -2;
    }

    if (no_mmap) {
        make_mmaps_read_in_memory(width, height);
    } else {
        make_mmaps(width, height);
    }

    return 0;
}

int8_t connect4_probe(uint64_t player, uint64_t mask) {
    return probe_board_mmap(player, mask);
}

void connect4_cleanup(int width, int height) {
    free_mmaps(width, height);
    if (mmaps) free(mmaps);
    if (st_sizes) free(st_sizes);
    if (in_memory) free(in_memory);
    
    // Reset globals to NULL to avoid double free if called again
    mmaps = NULL;
    st_sizes = NULL;
    in_memory = NULL;
}

bool connect4_is_legal_move(uint64_t player, uint64_t mask, uint8_t col) {
    return is_legal_move(player, mask, col);
}

void connect4_play_column(uint64_t* player, uint64_t* mask, uint8_t col) {
    play_column(player, mask, col);
}

uint64_t connect4_get_column_mask(uint8_t col) {
    return column_mask(col);
}

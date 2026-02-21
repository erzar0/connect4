#ifndef CONNECT4_BRIDGE_H
#define CONNECT4_BRIDGE_H

#include <stdint.h>
#include <stdbool.h>

// Initialize the mmaps for a given board size and folder
// Returns 0 on success, non-zero on error
int connect4_init(int width, int height, const char* folder, bool no_mmap);

// Probe a board position
// Returns 1 for win, 0 for draw, -1 for loss
int8_t connect4_probe(uint64_t player, uint64_t mask);

// Clean up mmaps
void connect4_cleanup(int width, int height);

// Board manipulation (optional but useful)
bool connect4_is_legal_move(uint64_t player, uint64_t mask, uint8_t col);
void connect4_play_column(uint64_t* player, uint64_t* mask, uint8_t col);
uint64_t connect4_get_column_mask(uint8_t col);

#endif

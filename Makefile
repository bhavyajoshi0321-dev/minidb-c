CC ?= cc
CFLAGS ?= -std=c17 -O2 -Wall -Wextra -Wpedantic -Werror
minidb: minidb.c
	$(CC) $(CFLAGS) $< -o $@
test: minidb
	python3 tests/test.py
clean:
	rm -f minidb

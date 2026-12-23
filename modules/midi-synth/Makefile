CC ?= cc
CFLAGS ?= -O2 -g -std=c99 -Wall -Wextra -Wshadow -Wpointer-arith
CPPFLAGS += -Iinclude
LDLIBS += -lm

SRC := src/midi_player.c tools/midi_render.c
HDR := include/midi_player.h
STATE_SRC := src/midi_player.c tests/state_test.c

.PHONY: all san clean test

all: midi_render state_test

midi_render: $(SRC) $(HDR)
	$(CC) $(CPPFLAGS) $(CFLAGS) -o $@ $(SRC) $(LDLIBS)

state_test: $(STATE_SRC) $(HDR)
	$(CC) $(CPPFLAGS) $(CFLAGS) -o $@ $(STATE_SRC) $(LDLIBS)

test: midi_render state_test
	python3 tests/regress.py

san: midi_render_san state_test_san

midi_render_san: $(SRC) $(HDR)
	$(CC) $(CPPFLAGS) -O1 -g -std=c99 -Wall -Wextra \
		-fsanitize=address,undefined -fno-omit-frame-pointer \
		-o $@ $(SRC) $(LDLIBS)

state_test_san: $(STATE_SRC) $(HDR)
	$(CC) $(CPPFLAGS) -O1 -g -std=c99 -Wall -Wextra \
		-fsanitize=address,undefined -fno-omit-frame-pointer \
		-o $@ $(STATE_SRC) $(LDLIBS)

clean:
	rm -f midi_render midi_render_san state_test state_test_san

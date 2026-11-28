# Problem Solving Skills - I (BCA-S114) practicals by Prafull Joshi
# Type "make" to build all programs, "make clean" to remove them.
# Every program gets a build stamp (date, time and git commit) with -D,
# and prints it at the top of its output.

CC = gcc
STAMP := $(shell date '+%d-%m-%Y %H:%M:%S %Z') commit $(shell git rev-parse --short HEAD 2>/dev/null || echo none)
CFLAGS = -Wall -Wextra -DBUILD_STAMP='"$(STAMP)"'

PROGRAMS = 01_even_odd 02_largest_two 03_pos_neg_zero 04_sum_of_digits \
           05_multiplication_table 06_factorial 07_reverse_number \
           08_palindrome 09_largest_array 10_sum_array

all: $(PROGRAMS)

%: %.c pj.h
	$(CC) $(CFLAGS) $< -o $@

clean:
	rm -f $(PROGRAMS)

.PHONY: all clean

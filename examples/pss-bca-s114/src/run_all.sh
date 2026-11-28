#!/bin/sh
# Build every practical with make, then run each one with sample input.
# Usage: ./run_all.sh

set -e
cd "$(dirname "$0")"
make --no-print-directory

run() {
    echo
    echo "===== $1 ====="
    printf "%b" "$2" | "./$1"
}

run 01_even_odd "1042\n"
run 02_largest_two "86\n91\n"
run 03_pos_neg_zero "-3.5\n"
run 04_sum_of_digits "4072\n"
run 05_multiplication_table "7\n"
run 06_factorial "6\n"
run 07_reverse_number "1234\n"
run 08_palindrome "12321\n"
run 09_largest_array "5\n67\n84\n91\n73\n88\n"
run 10_sum_array "5\n4\n5\n3\n4\n5\n"

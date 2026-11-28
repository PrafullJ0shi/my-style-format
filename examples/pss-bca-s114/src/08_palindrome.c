/*
 * Practical 8: Check Palindrome Number
 * A security system validates numeric IDs that read the same both ways.
 * Written by: Prafull Joshi
 * Course: Problem Solving Skills - I (BCA-S114)
 */
#include <stdio.h>
#include "pj.h"

int main(void)
{
    int id, n, remainder, reversed;

    pj_header(8);
    printf("Enter numeric ID: ");
    scanf("%d", &id);

    n = id;
    if (n < 0) {
        n = -n;
    }

    reversed = 0;
    while (n > 0) {
        remainder = n % 10;
        reversed = reversed * 10 + remainder;
        n = n / 10;
    }

    if (id < 0) {
        /* a leading minus sign means the ID is not a palindrome */
        printf("%d is not a palindrome.\n", id);
    } else if (id == reversed) {
        printf("%d is a palindrome.\n", id);
    } else {
        printf("%d is not a palindrome.\n", id);
    }

    return 0;
}

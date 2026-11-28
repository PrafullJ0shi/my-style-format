/*
 * Practical 10: Calculate Sum of Array Elements
 * A survey system stores responses in an array; sum all elements.
 * Written by: Prafull Joshi
 * Course: Problem Solving Skills - I (BCA-S114)
 */
#include <stdio.h>
#include "pj.h"

int main(void)
{
    int responses[100];
    int n, i, sum;

    pj_header(10);
    printf("Enter the number of responses: ");
    scanf("%d", &n);

    if (n < 1 || n > 100) {
        printf("Please enter a count between 1 and 100.\n");
        return 0;
    }

    for (i = 0; i < n; i++) {
        printf("Enter response %d: ", i + 1);
        scanf("%d", &responses[i]);
    }

    sum = 0;
    for (i = 0; i < n; i++) {
        sum = sum + responses[i];
    }

    printf("The sum of all responses is %d.\n", sum);
    return 0;
}

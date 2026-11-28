/*
 * Practical 9: Find the Largest Element in an Array
 * Find the highest mark from a list of student scores.
 * Written by: Prafull Joshi
 * Course: Problem Solving Skills - I (BCA-S114)
 */
#include <stdio.h>
#include "pj.h"

int main(void)
{
    int marks[100];
    int n, i, largest;

    pj_header(9);
    printf("Enter the number of students: ");
    scanf("%d", &n);

    if (n < 1 || n > 100) {
        printf("Please enter a count between 1 and 100.\n");
        return 0;
    }

    for (i = 0; i < n; i++) {
        printf("Enter mark %d: ", i + 1);
        scanf("%d", &marks[i]);
    }

    largest = marks[0];
    for (i = 1; i < n; i++) {
        if (marks[i] > largest) {
            largest = marks[i];
        }
    }

    printf("The highest mark is %d.\n", largest);
    return 0;
}

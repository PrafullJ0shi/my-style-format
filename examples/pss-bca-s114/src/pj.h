/*
 * pj.h - shared header for my practicals.
 * Prints my name, the course code, the program number and the build stamp
 * at the start of every program, so every real output shows who wrote it.
 * Written by: Prafull Joshi
 * Course: Problem Solving Skills - I (BCA-S114)
 */
#ifndef PJ_H
#define PJ_H

#include <stdio.h>

/* BUILD_STAMP is passed by the Makefile with -D: build date, time and git commit. */
#ifndef BUILD_STAMP
#define BUILD_STAMP "not set (build with make)"
#endif

static void pj_header(int number)
{
    printf("== Prafull Joshi | BCA-S114 | P%02d ==\n", number);
    printf("Build: %s\n", BUILD_STAMP);
}

#endif

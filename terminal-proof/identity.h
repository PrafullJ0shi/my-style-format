/*
 * identity.h - shared header for my programs (My Style Format, terminal-proof module).
 *
 * Every program calls msf_header(n) first. It prints who wrote the program, the course
 * code, the program number and the build stamp. So every real output shows its author,
 * and a copied file shows a different stamp.
 *
 * The Makefile passes the values with -D, so nothing here is edited per assignment:
 *   -DMSF_NAME='"Your Name"' -DMSF_COURSE='"CODE-123"' -DBUILD_STAMP='"date time commit"'
 */
#ifndef MSF_IDENTITY_H
#define MSF_IDENTITY_H

#include <stdio.h>

#ifndef MSF_NAME
#define MSF_NAME "unknown author (build with make)"
#endif
#ifndef MSF_COURSE
#define MSF_COURSE "unknown course"
#endif
#ifndef BUILD_STAMP
#define BUILD_STAMP "not set (build with make)"
#endif

static void msf_header(int number)
{
    printf("== %s | %s | P%02d ==\n", MSF_NAME, MSF_COURSE, number);
    printf("Build: %s\n", BUILD_STAMP);
}

#endif

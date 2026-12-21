/*
 * dock.c — a C stand-in for the controller of a loading dock.
 *
 * There is no hardware in this sample. This program plays the controller of
 * dock 7, its door, the trailer restraint (a hook on the trailer's rear bar)
 * and the driver's light. The controller itself opens the door only while
 * the restraint is engaged, and keeps the restraint on while the door is
 * open, so a trailer cannot drive off with a forklift on its ramp. The hook
 * engages only on a trailer's rear bar: with no trailer at the dock it finds
 * nothing and the restraint is refused, so the door can never open onto an
 * empty bay. "pull" stands in for the driver pulling away, "backin" for a
 * trailer backing in to the bumpers. It reports every 0.3 s.
 *
 *   in:  hook | release | open | close | pull | backin
 *   out: {"event":"refused: door stays shut, the trailer restraint is not engaged"}
 *        {"hooked":false,"door":"closed","trailer":true}
 *
 * Build: cc -O2 -o dock dock.c
 */
#include <stdio.h>
#include <string.h>
#include <sys/select.h>

int main(void) {
    setvbuf(stdout, NULL, _IOLBF, 0);
    /* Unbuffered: a second command already sent must stay visible to select(). */
    setvbuf(stdin, NULL, _IONBF, 0);
    int hooked = 0, open = 0, trailer = 1;
    char line[32];
    for (;;) {
        fd_set fds;
        FD_ZERO(&fds);
        FD_SET(0, &fds);
        struct timeval tv = { 0, 300000 };
        if (select(1, &fds, NULL, NULL, &tv) > 0) {
            if (!fgets(line, sizeof line, stdin)) return 0;
            if (strncmp(line, "hook", 4) == 0) {
                if (!trailer) {
                    printf("{\"event\":\"refused: no trailer at the dock · the hook found no rear bar\"}\n");
                } else if (!hooked) {
                    hooked = 1;
                    printf("{\"event\":\"restraint engaged on the trailer's rear bar · driver light red\"}\n");
                }
            } else if (strncmp(line, "release", 7) == 0) {
                if (open) {
                    printf("{\"event\":\"refused: the restraint stays on while the door is open\"}\n");
                } else if (hooked) {
                    hooked = 0;
                    printf("{\"event\":\"restraint released · driver light green\"}\n");
                }
            } else if (strncmp(line, "open", 4) == 0) {
                if (!hooked) {
                    printf("{\"event\":\"refused: door stays shut, the trailer restraint is not engaged\"}\n");
                } else if (!open) {
                    open = 1;
                    printf("{\"event\":\"door opened\"}\n");
                }
            } else if (strncmp(line, "close", 5) == 0) {
                if (open) {
                    open = 0;
                    printf("{\"event\":\"door closed\"}\n");
                }
            } else if (strncmp(line, "pull", 4) == 0) {
                if (hooked) printf("{\"event\":\"held: the trailer tried to pull away, the restraint holds it\"}\n");
                else if (trailer) {
                    trailer = 0;
                    printf("{\"event\":\"the trailer pulled away · the dock is empty\"}\n");
                }
            } else if (strncmp(line, "backin", 6) == 0) {
                if (!trailer) {
                    trailer = 1;
                    printf("{\"event\":\"a trailer backed in to the bumpers\"}\n");
                }
            }
        }
        printf("{\"hooked\":%s,\"door\":\"%s\",\"trailer\":%s}\n", hooked ? "true" : "false", open ? "open" : "closed",
               trailer ? "true" : "false");
    }
}

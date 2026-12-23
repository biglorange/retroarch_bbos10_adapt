#define _QNX_SOURCE
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>
#include <errno.h>
#include <screen/screen.h>

static screen_context_t ctx;
static screen_display_t disp;
static int seq = 2000;
static int send_pid = 0;

static void die(const char *m)
{
    fprintf(stderr, "%s: errno=%d (%s)\n", m, errno, strerror(errno));
    exit(1);
}

static void touch_event(int type, int x, int y, int touch_id)
{
    screen_event_t ev;
    int pos[2] = { x, y };
    int sz[2] = { 4, 4 };
    int rc;
    if (screen_create_event(&ev))
        die("create_event");
    rc = screen_set_event_property_iv(ev, SCREEN_PROPERTY_TYPE, &type);
    if (rc) fprintf(stderr, "set TYPE rc=%d errno=%d\n", rc, errno);
    rc = screen_set_event_property_iv(ev, SCREEN_PROPERTY_POSITION, pos);
    if (rc) fprintf(stderr, "set POS rc=%d errno=%d\n", rc, errno);
    rc = screen_set_event_property_iv(ev, SCREEN_PROPERTY_SOURCE_POSITION, pos);
    if (rc) fprintf(stderr, "set SPOS rc=%d errno=%d\n", rc, errno);
    rc = screen_set_event_property_iv(ev, SCREEN_PROPERTY_SIZE, sz);
    if (rc) fprintf(stderr, "set SIZE rc=%d errno=%d\n", rc, errno);
    rc = screen_set_event_property_iv(ev, SCREEN_PROPERTY_SOURCE_SIZE, sz);
    if (rc) fprintf(stderr, "set SSIZE rc=%d errno=%d\n", rc, errno);
    rc = screen_set_event_property_iv(ev, SCREEN_PROPERTY_TOUCH_ID, &touch_id);
    if (rc) fprintf(stderr, "set TID rc=%d errno=%d\n", rc, errno);
    rc = screen_set_event_property_iv(ev, SCREEN_PROPERTY_SEQUENCE_ID, &seq);
    if (rc) fprintf(stderr, "set SEQ rc=%d errno=%d\n", rc, errno);
    seq++;
    errno = 0;
    if (send_pid > 0)
        rc = screen_send_event(ctx, ev, send_pid);
    else
        rc = screen_inject_event(disp, ev);
    if (rc) {
        fprintf(stderr, "inject touch pid=%d type=%d x=%d y=%d tid=%d rc=%d errno=%d (%s)\n",
                send_pid, type, x, y, touch_id, rc, errno, strerror(errno));
        exit(1);
    }
    screen_destroy_event(ev);
}

static void joy_event(int dx, int dy, int buttons)
{
    screen_event_t ev;
    int type = SCREEN_EVENT_JOYSTICK;
    int disp2[2] = { dx, dy };
    int rc;
    if (screen_create_event(&ev))
        die("create_event");
    rc = screen_set_event_property_iv(ev, SCREEN_PROPERTY_TYPE, &type);
    if (rc) fprintf(stderr, "set jTYPE rc=%d errno=%d\n", rc, errno);
    rc = screen_set_event_property_iv(ev, SCREEN_PROPERTY_DISPLACEMENT, disp2);
    if (rc) fprintf(stderr, "set DISP rc=%d errno=%d\n", rc, errno);
    rc = screen_set_event_property_iv(ev, SCREEN_PROPERTY_BUTTONS, &buttons);
    if (rc) fprintf(stderr, "set BTN rc=%d errno=%d\n", rc, errno);
    rc = screen_set_event_property_iv(ev, SCREEN_PROPERTY_SEQUENCE_ID, &seq);
    if (rc) fprintf(stderr, "set SEQ rc=%d errno=%d\n", rc, errno);
    seq++;
    errno = 0;
    if (send_pid > 0)
        rc = screen_send_event(ctx, ev, send_pid);
    else
        rc = screen_inject_event(disp, ev);
    if (rc) {
        fprintf(stderr, "inject joy pid=%d dx=%d dy=%d btn=%d rc=%d errno=%d (%s)\n",
                send_pid, dx, dy, buttons, rc, errno, strerror(errno));
        exit(1);
    }
    screen_destroy_event(ev);
}

int main(int argc, char **argv)
{
    FILE *f;
    char line[256];
    int nd = 0, chosen = -1, i;
    screen_display_t *disps;
    const char *script = NULL;
    if (argc < 2) {
        fprintf(stderr, "usage: %s SCRIPT_FILE\n", argv[0]);
        return 2;
    }
    script = argv[1];
    { const char *e = getenv("M8_INJECT_PID"); if (e) send_pid = atoi(e); }
    if (screen_create_context(&ctx, SCREEN_INPUT_PROVIDER_CONTEXT))
        die("create_context");
    if (screen_get_context_property_iv(ctx, SCREEN_PROPERTY_DISPLAY_COUNT, &nd))
        die("display_count");
    if (nd <= 0) { fprintf(stderr, "no displays\n"); return 1; }
    disps = calloc(nd, sizeof(*disps));
    if (screen_get_context_property_pv(ctx, SCREEN_PROPERTY_DISPLAYS, (void **)disps))
        die("displays");
    for (i = 0; i < nd; i++) {
        int idv = -1, szv[2] = { -1, -1 }, att = -1;
        screen_get_display_property_iv(disps[i], SCREEN_PROPERTY_ID, &idv);
        screen_get_display_property_iv(disps[i], SCREEN_PROPERTY_SIZE, szv);
        screen_get_display_property_iv(disps[i], SCREEN_PROPERTY_ATTACHED, &att);
        fprintf(stderr, "display[%d] ptr=%p id=%d %dx%d attached=%d\n",
                i, (void *)disps[i], idv, szv[0], szv[1], att);
        if (szv[0] == 720 && szv[1] == 720)
            chosen = i;
    }
    if (chosen < 0)
        chosen = 0;
    disp = disps[chosen];
    fprintf(stderr, "chosen display[%d]\n", chosen);
    f = fopen(script, "r");
    if (!f) die("open script");
    while (fgets(line, sizeof(line), f)) {
        char cmd[32];
        int a, b, c, d;
        if (line[0] == '#' || line[0] == '\n' || line[0] == '\r')
            continue;
        if (sscanf(line, "%31s", cmd) != 1)
            continue;
        if (!strcmp(cmd, "sleep") && sscanf(line, "sleep %d", &a) == 1) {
            fprintf(stderr, "CMD sleep %d\n", a);
            usleep(a * 1000);
        } else if (!strcmp(cmd, "down") && sscanf(line, "down %d %d %d", &a, &b, &c) == 3) {
            fprintf(stderr, "CMD down %d %d %d\n", a, b, c);
            touch_event(SCREEN_EVENT_MTOUCH_TOUCH, a, b, c);
        } else if (!strcmp(cmd, "move") && sscanf(line, "move %d %d %d", &a, &b, &c) == 3) {
            fprintf(stderr, "CMD move %d %d %d\n", a, b, c);
            touch_event(SCREEN_EVENT_MTOUCH_MOVE, a, b, c);
        } else if (!strcmp(cmd, "up") && sscanf(line, "up %d %d %d", &a, &b, &c) == 3) {
            fprintf(stderr, "CMD up %d %d %d\n", a, b, c);
            touch_event(SCREEN_EVENT_MTOUCH_RELEASE, a, b, c);
        } else if (!strcmp(cmd, "joy") && sscanf(line, "joy %d %d %d", &a, &b, &c) == 3) {
            fprintf(stderr, "CMD joy %d %d %d\n", a, b, c);
            joy_event(a, b, c);
        } else {
            fprintf(stderr, "BAD LINE: %s", line);
        }
    }
    fclose(f);
    fprintf(stderr, "SEQ_DONE\n");
    return 0;
}

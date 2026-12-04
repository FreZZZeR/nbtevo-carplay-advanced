"""1.5.0, issue #28 (BMW F06 640i, NBTevo_Y24073J, MOST HUD with an analog cluster, HUD-only install): the cluster refused our
texts on the 6WA profile's handles (2 / 3 / 4), and the navigation's own texts were on 0x0c / 0x10 / 0x0d, which its owner read
from the HUD's answers to the BMW navigation while it guided ("seen 0101>201f fkt 210 op d len 3: 00 0c 00", 00 10 00,
00 0d 00). src/hud.h now learns them from those answers (textSeen / learnTexts), built for the computer with the DSI stream
stubbed:
  * three different text handles answered within 500 ms are a maneuver's texts, street / distance / unit in that order, taken once
    the middle one is also the one updated most and our own texts were refused;
  * kept in hud_texts_seen and used at the next start (textOverride) when no set-up map and no hud_text_handles decide;
  * never on a 6WB, never over hud_text_handles, never without a refusal of ours, never with more than three text handles."""
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
HARNESS = r'''
#include <cstdio>
#include <cstdlib>
#include <cstring>
extern "C" {
int open(const char *, int, ...);
long read(int, void *, unsigned long);
long write(int, const void *, unsigned long);
int close(int);
int unlink(const char *);
int usleep(unsigned) { return 0; }
}
#include "src/hud.h"
using namespace hud;
static void inject(unsigned char inst, unsigned short src, unsigned short dst, unsigned short fkt, unsigned char op,
                   const unsigned char *d, unsigned n) {
  static unsigned char m[400];
  memset(m, 0, sizeof m);
  m[4] = 2;
  m[12] = (unsigned char)dst; m[13] = (unsigned char)(dst >> 8);
  m[14] = (unsigned char)src; m[15] = (unsigned char)(src >> 8);
  m[16] = 0x82; m[17] = inst; m[18] = (unsigned char)fkt; m[19] = (unsigned char)(fkt >> 8); m[20] = op;
  m[28] = (unsigned char)n; m[29] = (unsigned char)(n >> 8);
  memcpy(m + 32, d, n);
  static char is[0x50];
  memset(is, 0, sizeof is);
  *(unsigned *)(is + 0x48) = kInfoMessage;
  *(unsigned *)(is + 0x08) = 32 + n;
  *(const unsigned char **)(is + 0x10) = m;
  onData(0, is);
}
static void sCtor(void *, void *, void *, int, unsigned, unsigned, unsigned, const void *, const void *, int) {}
static void sWrite(void *, const void *, unsigned) {}
static int sSend(void *, int) { return 0; }
static void sDtor(void *) {}
static void logLine(const char *m) { printf("# %s\n", m); }
static void texts() { printf("TEXTS %u %u %u\n", hStreet, hDist, hUnit); }
int main() {
  g_log = logLine;
  S.streamCtor = sCtor; S.streamWrite = sWrite; S.streamSend = sSend; S.streamDtor = sDtor;
  static char cli[0x400];
  g_cli = cli; g_attached = 1; g_registered = 1; g_client = 7; g_self = 0x205e; g_host = 0x0101; g_hostOf[0] = 0x0101;
  char line[256];
  while (fgets(line, sizeof line, stdin)) {
    line[strcspn(line, "\n")] = 0;
    char cmd[16] = ""; unsigned a = 0;
    sscanf(line, "%15s %x", cmd, &a);
    if (!strcmp(cmd, "clock")) g_fakeMs = (unsigned)strtoul(line + 6, 0, 10);
    else if (!strcmp(cmd, "seen")) {          // the HUD's answer to the BMW navigation's SetText on handle a (0101 -> 201f)
      const unsigned char d[3] = { (unsigned char)(a >> 8), (unsigned char)a, 0 };
      inject(0, 0x0101, 0x201f, 0x210, 0xD, d, 3);
    } else if (!strcmp(cmd, "refused")) {     // our SetText on handle a refused (as "00 03 06 01" on the F06)
      const unsigned char d[4] = { (unsigned char)(a >> 8), (unsigned char)a, 6, 1 };
      inject(0, 0x0101, g_self, 0x210, 9, d, 4);
    } else if (!strcmp(cmd, "learn")) { printf("LEARNT %d\n", learnTexts()); texts(); }
    else if (!strcmp(cmd, "override")) { textOverride(); texts(); }
    else if (!strcmp(cmd, "6wb")) use6wb("test");
    else if (!strcmp(cmd, "known")) { hudh::Map m = { 1, 7, 8, 9, 5, 6, 0 }; useMap(m, "test"); texts(); }
    fflush(stdout);
  }
}
'''

# the F06's navigation while it guides: a maneuver's three texts in one go, then the distance alone, twice a maneuver
F06 = ['clock 1000', 'seen c', 'clock 1040', 'seen 10', 'clock 1080', 'seen d',
       'clock 3000', 'seen 10', 'clock 5000', 'seen 10', 'clock 7000', 'seen 10',
       'clock 9000', 'seen c', 'clock 9030', 'seen 10', 'clock 9060', 'seen d', 'clock 11000', 'seen 10']


class HudTextsSeen(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if not shutil.which('clang++'):
            raise unittest.SkipTest('clang++ not found')
        cls.tmp = tempfile.TemporaryDirectory(prefix='hud-texts-')
        cls.dir = Path(cls.tmp.name)
        (cls.dir / 'h.cpp').write_text(HARNESS)
        cls.exe = cls.dir / 'h'
        subprocess.run(['clang++', '-std=c++11', '-w', '-DHUD_FAKE_CLOCK', '-DHUD_SWITCHES="%s/sw/"' % cls.dir,
                        '-DHUD_PPS="%s/routeguidance"' % cls.dir, '-I', str(ROOT), '-I', str(ROOT / 'src'), '-o', str(cls.exe),
                        str(cls.dir / 'h.cpp')], check=True)

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def setUp(self):
        sw = self.dir / 'sw'
        if sw.exists():
            shutil.rmtree(sw)
        sw.mkdir()

    def run_h(self, *cmds):
        r = subprocess.run([str(self.exe)], input='\n'.join(cmds) + '\n', capture_output=True, text=True, timeout=60)
        self.assertEqual(r.returncode, 0, r.stderr)
        return r.stdout.splitlines()

    @staticmethod
    def line(out, head):
        return [l for l in out if l.startswith(head)]

    def kept(self):
        f = self.dir / 'sw' / 'hud_texts_seen'
        return f.read_text().split() if f.exists() else None

    def test_f06_learns_street_distance_unit(self):
        out = self.run_h('refused 3', 'refused 3', *F06, 'learn')
        self.assertEqual(self.line(out, 'LEARNT'), ['LEARNT 1'])
        self.assertEqual(self.line(out, 'TEXTS'), ['TEXTS 12 16 13'])                # 0x0c 0x10 0x0d, as hud_text_handles 12 16 13
        self.assertEqual(self.kept(), ['12', '16', '13'])
        self.assertTrue([l for l in out if "learnt from the BMW navigation's texts" in l])

    def test_learnt_once(self):
        out = self.run_h('refused 3', 'refused 3', *F06, 'learn', 'learn')
        self.assertEqual(self.line(out, 'LEARNT'), ['LEARNT 1', 'LEARNT 0'])

    def test_kept_texts_used_at_the_next_start(self):
        self.run_h('refused 3', 'refused 3', *F06, 'learn')
        out = self.run_h('override')
        self.assertEqual(self.line(out, 'TEXTS'), ['TEXTS 12 16 13'])
        self.assertTrue([l for l in out if 'hud_texts_seen' in l])

    def test_kept_texts_refused_are_learnt_again(self):
        (self.dir / 'sw' / 'hud_texts_seen').write_text('2 3 4\n')                 # kept, but refused on this cluster
        out = self.run_h('override', 'refused 3', 'refused 3', *F06, 'learn')
        self.assertEqual(self.line(out, 'LEARNT'), ['LEARNT 1'])
        self.assertEqual(self.line(out, 'TEXTS')[-1], 'TEXTS 12 16 13')
        self.assertEqual(self.kept(), ['12', '16', '13'])

    def test_not_without_our_texts_refused(self):
        out = self.run_h(*F06, 'learn', 'refused 3', 'learn')
        self.assertEqual(self.line(out, 'LEARNT'), ['LEARNT 0', 'LEARNT 0'])        # one refusal is not enough
        out = self.run_h(*F06, 'refused 3', 'refused 3', 'learn')                    # the order of the two does not matter
        self.assertEqual(self.line(out, 'LEARNT'), ['LEARNT 1'])

    def test_not_on_a_6wb(self):
        out = self.run_h('6wb', 'refused 1a', 'refused 1a', *F06, 'learn')
        self.assertEqual(self.line(out, 'LEARNT'), ['LEARNT 0'])

    def test_not_over_hud_text_handles(self):
        (self.dir / 'sw' / 'hud_text_handles').write_text('0x0c 0x12 0x0f\n')
        out = self.run_h('override', 'refused 3', 'refused 3', *F06, 'learn')
        self.assertEqual(self.line(out, 'LEARNT'), ['LEARNT 0'])
        self.assertEqual(self.line(out, 'TEXTS')[-1], 'TEXTS 12 18 15')
        self.assertIsNone(self.kept())

    def test_not_over_a_set_up_map(self):
        out = self.run_h('known', 'refused 8', 'refused 8', *F06, 'learn')
        self.assertEqual(self.line(out, 'LEARNT'), ['LEARNT 0'])
        self.assertEqual(self.line(out, 'TEXTS')[-1], 'TEXTS 7 8 9')

    def test_no_burst_no_learning(self):
        # the three handles, but never together within 500 ms: their order is not known
        slow = ['clock 1000', 'seen c', 'clock 2000', 'seen 10', 'clock 3000', 'seen d', 'clock 4000', 'seen 10', 'clock 5000',
                'seen 10']
        out = self.run_h('refused 3', 'refused 3', *slow, 'learn')
        self.assertEqual(self.line(out, 'LEARNT'), ['LEARNT 0'])

    def test_distance_must_be_the_middle_one(self):
        # a burst whose middle handle is not the one updated most: not taken
        odd = ['clock 1000', 'seen 10', 'clock 1040', 'seen c', 'clock 1080', 'seen d', 'clock 3000', 'seen 10', 'clock 5000',
               'seen 10', 'clock 7000', 'seen 10']
        out = self.run_h('refused 3', 'refused 3', *odd, 'learn')
        self.assertEqual(self.line(out, 'LEARNT'), ['LEARNT 0'])
        self.assertIsNone(self.kept())

    def test_more_than_three_text_handles(self):
        more = F06 + ['clock 12000', 'seen 14', 'clock 12500', 'seen 14']           # a fourth text field (a clock, the ETA...)
        out = self.run_h('refused 3', 'refused 3', *more, 'learn')
        self.assertEqual(self.line(out, 'LEARNT'), ['LEARNT 0'])

    def test_our_own_answers_do_not_count(self):
        # answers to our client (dst = g_self) are ours, not the navigation's
        out = self.run_h('refused 3', 'refused 3', 'learn')
        self.assertEqual(self.line(out, 'LEARNT'), ['LEARNT 0'])


if __name__ == '__main__':
    unittest.main()

import javax.microedition.lcdui.Canvas;
import javax.microedition.lcdui.Display;
import javax.microedition.lcdui.Font;
import javax.microedition.lcdui.Graphics;
import javax.microedition.midlet.MIDlet;

/** Controlled text fixture: same glyphs at SMALL/MEDIUM/LARGE, dark-on-light
 * and light-on-dark, for offline clarity measurements. */
public final class FontMatrix extends MIDlet {
    private static final int[] SIZES = {
        Font.SIZE_SMALL, Font.SIZE_MEDIUM, Font.SIZE_LARGE
    };
    private static final String SAMPLE = "字体清晰Ab12,.";

    private static final class Screen extends Canvas {
        Screen() { setFullScreenMode(true); }
        protected void paint(Graphics g) {
            g.setColor(0xFFFFFFFF);
            g.fillRect(0, 0, getWidth(), getHeight());
            int y = 10;
            for (int i = 0; i < SIZES.length; i++) {
                Font f = Font.getFont(Font.FACE_SYSTEM, Font.STYLE_PLAIN, SIZES[i]);
                g.setFont(f);
                g.setColor(0xFF000000);
                g.drawString(SAMPLE, 8, y, Graphics.TOP | Graphics.LEFT);
                y += f.getHeight() + 4;
                g.drawString("开启音乐?是否", 8, y, Graphics.TOP | Graphics.LEFT);
                y += f.getHeight() + 10;
            }
            g.setColor(0xFF000000);
            g.fillRect(0, y, getWidth(), 60);
            y += 8;
            for (int i = 0; i < SIZES.length; i++) {
                Font f = Font.getFont(Font.FACE_SYSTEM, Font.STYLE_PLAIN, SIZES[i]);
                g.setFont(f);
                g.setColor(0xFFFFFFFF);
                g.drawString(SAMPLE, 8, y, Graphics.TOP | Graphics.LEFT);
                y += f.getHeight() + 4;
            }
        }
    }

    public void startApp() {
        final Screen screen = new Screen();
        Display.getDisplay(this).setCurrent(screen);
        Thread tick = new Thread(new Runnable() {
            public void run() {
                while (true) {
                    screen.repaint();
                    try { Thread.sleep(1000); } catch (InterruptedException e) { return; }
                }
            }
        });
        tick.start();
    }
    public void pauseApp() { }
    public void destroyApp(boolean unconditional) { }
}

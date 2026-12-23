import javax.microedition.lcdui.Canvas;
import javax.microedition.lcdui.Display;
import javax.microedition.lcdui.Font;
import javax.microedition.lcdui.Graphics;
import javax.microedition.m3g.*;
import javax.microedition.midlet.MIDlet;

/** Static 3D + 2D composition fixture for checking the complete HD mirror frame. */
public final class M3GStillDemo extends MIDlet {
    static final class S extends Canvas {
        S() { setFullScreenMode(true); }
        protected void paint(Graphics g) {
            g.setColor(0xFFFFFFFF);
            g.fillRect(0, 0, 80, getHeight());
            g.setColor(0xFF000000);
            g.fillRect(80, 0, 160, getHeight());
            Graphics3D g3d = Graphics3D.getInstance();
            VertexBuffer vb = new VertexBuffer();
            VertexArray pos = new VertexArray(4, 3, 2);
            pos.set(0, 4, new short[] {
                -1, 1, -5, 1, 1, -5, -1, -1, -5, 1, -1, -5
            });
            vb.setPositions(pos, 1.0f, null);
            IndexBuffer ib = new TriangleStripArray(new int[] { 0, 1, 2, 3 }, new int[] { 4 });
            Appearance app = new Appearance();
            Material mat = new Material();
            mat.setColor(Material.DIFFUSE, 0xFF00CC44);
            app.setMaterial(mat);
            g3d.bindTarget(g);
            g3d.setViewport(60, 70, 120, 100);
            g3d.setCamera(new Camera(), new Transform());
            g3d.render(vb, ib, app, new Transform());
            g3d.releaseTarget();
            g.setColor(0xFFFFFFFF);
            g.setFont(Font.getFont(Font.FACE_SYSTEM, Font.STYLE_BOLD, Font.SIZE_MEDIUM));
            g.drawString("M3G+2D 字体", 104, 210, Graphics.TOP | Graphics.LEFT);
            g.setColor(0xFFFF0000);
            g.fillRect(100, 260, 20, 20);
        }
    }
    public void startApp() {
        final S s = new S();
        Display.getDisplay(this).setCurrent(s);
        Thread t = new Thread(new Runnable() {
            public void run() {
                while (true) {
                    s.repaint();
                    try { Thread.sleep(1000); } catch (Exception e) { return; }
                }
            }
        });
        t.start();
    }
    public void pauseApp() { }
    public void destroyApp(boolean b) { }
}

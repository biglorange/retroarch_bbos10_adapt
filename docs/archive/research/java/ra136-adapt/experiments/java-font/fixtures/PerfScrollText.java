import javax.microedition.lcdui.*;
import javax.microedition.midlet.MIDlet;
public final class PerfScrollText extends MIDlet {
  static final class S extends Canvas {
    S(){ setFullScreenMode(true); }
    int tick;
    protected void paint(Graphics g){
      tick++;
      g.setColor(0xFFFFFFFF); g.fillRect(0,0,getWidth(),getHeight());
      g.setColor(0xFF000000);
      for (int i=0;i<12;i++) {
        int size = (i%3==0)?Font.SIZE_SMALL:((i%3==1)?Font.SIZE_MEDIUM:Font.SIZE_LARGE);
        g.setFont(Font.getFont(Font.FACE_SYSTEM,(i%4==0)?Font.STYLE_BOLD:Font.STYLE_PLAIN,size));
        String s = "字体清晰Ab12,. 开启音乐?是否 " + i;
        int y = 10 + i*24 - (tick % 24);
        g.drawString(s, 8, y, Graphics.TOP|Graphics.LEFT);
      }
      g.setColor(0xFFFF0000); g.drawLine(0,300,239,300);
    }
  }
  public void startApp(){ final S s=new S(); Display.getDisplay(this).setCurrent(s); Thread t=new Thread(new Runnable(){public void run(){while(true){s.repaint();try{Thread.sleep(1);}catch(Exception e){return;}}}}); t.start(); }
  public void pauseApp(){} public void destroyApp(boolean b){}
}

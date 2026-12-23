import java.lang.reflect.Field;
import java.io.File;
import com.qnx.bbt.deploy.Deploy;

public class M10Deploy extends Deploy {
    private String passwordValue;
    private Object savedCookieFile;

    @Override
    protected void parseCommandLineOptions(String[] args) {
        Object cookie = getField("cookieFile");
        super.parseCommandLineOptions(args);
        setField("password", passwordValue);
        if (cookie != null)
            setField("cookieFile", cookie);
    }

    private Object getField(String name) {
        try {
            Field f = Deploy.class.getDeclaredField(name);
            f.setAccessible(true);
            return f.get(this);
        } catch (Exception e) {
            throw new RuntimeException("field_get_failed_" + name);
        }
    }

    private void setField(String name, Object value) {
        try {
            Field f = Deploy.class.getDeclaredField(name);
            f.setAccessible(true);
            f.set(this, value);
        } catch (Exception e) {
            throw new RuntimeException("field_set_failed_" + name);
        }
    }

    private static void sleepQuiet(long ms) {
        try { Thread.sleep(ms); } catch (InterruptedException ignored) { }
    }

    private static void waitGate(String gatePath, long timeoutMs) {
        if (gatePath == null || gatePath.length() == 0)
            return;
        File gate = new File(gatePath);
        long deadline = System.currentTimeMillis() + timeoutMs;
        while (System.currentTimeMillis() < deadline) {
            if (gate.exists())
                return;
            sleepQuiet(250);
        }
    }

    private static void setPassword(M10Deploy d) {
        String pw = System.getenv("Q10_PASSWORD");
        if (pw == null || pw.length() == 0)
            throw new IllegalStateException("Q10_PASSWORD environment variable not supplied");
        d.passwordValue = pw;
    }

    private static void clearPassword(M10Deploy d) {
        d.passwordValue = null;
        try {
            Field f = Deploy.class.getDeclaredField("password");
            f.setAccessible(true);
            f.set(d, null);
        } catch (Exception ignored) {
        }
    }

    private static void runStep(M10Deploy d, String label, String[] cmd) {
        System.out.println("M10_DEPLOY_STEP_BEGIN=" + label);
        System.out.flush();
        try {
            d.run(cmd);
            System.out.println("M10_DEPLOY_STEP_RC=" + label + ":0");
        } catch (Throwable t) {
            System.out.println("M10_DEPLOY_STEP_RC=" + label + ":1");
            System.out.println("M10_DEPLOY_STEP_ERROR=" + label + ":" + t.getClass().getSimpleName());
        }
        System.out.flush();
    }

    public static void main(String[] args) {
        if (args.length < 2) {
            System.err.println("usage: M10Deploy HOST MODE [ARG...]");
            System.exit(2);
        }
        String host = args[0];
        String mode = args[1];
        M10Deploy d = new M10Deploy();
        d.setUseMemoryCookieStore(true);
        int exitCode = 0;
        try {
            setPassword(d);
        } catch (Exception e) {
            System.out.println("M10_DEPLOY_PASSWORD_ENV=missing");
            System.exit(3);
        }
        System.out.println("M10_DEPLOY_PASSWORD_ENV=supplied");
        System.out.flush();
        try {
            if (mode.equals("diag")) {
                runStep(d, "test", new String[] {"-test", "-device", host});
                runStep(d, "listDeviceInfo", new String[] {"-listDeviceInfo", "-device", host});
                runStep(d, "listInstalledApps", new String[] {"-listInstalledApps", "-device", host});
            } else if (mode.equals("install")) {
                if (args.length < 3)
                    throw new IllegalArgumentException("install requires bar path");
                runStep(d, "install", new String[] {
                    "-installApp", "-devMode", "-device", host, "-package", args[2]
                });
            } else if (mode.equals("launch")) {
                if (args.length < 3)
                    throw new IllegalArgumentException("launch requires bar path");
                runStep(d, "launch", new String[] {
                    "-launchApp", "-device", host, "-package", args[2]
                });
            } else if (mode.equals("isrunning")) {
                if (args.length < 3)
                    throw new IllegalArgumentException("isrunning requires bar path");
                runStep(d, "isrunning", new String[] {
                    "-isAppRunning", "-device", host, "-package", args[2]
                });
            } else if (mode.equals("terminate")) {
                if (args.length < 3)
                    throw new IllegalArgumentException("terminate requires bar path");
                runStep(d, "terminate", new String[] {
                    "-terminateApp", "-device", host, "-package", args[2]
                });
            } else if (mode.equals("uninstall")) {
                if (args.length < 3)
                    throw new IllegalArgumentException("uninstall requires bar path");
                runStep(d, "uninstall", new String[] {
                    "-uninstallApp", "-devMode", "-device", host, "-package", args[2]
                });
            } else {
                throw new IllegalArgumentException("unknown mode: " + mode);
            }
        } catch (Throwable t) {
            System.out.println("M10_DEPLOY_FATAL=" + t.getClass().getSimpleName());
            exitCode = 1;
        } finally {
            clearPassword(d);
        }
        System.out.println("M10_DEPLOY_DONE=" + (exitCode == 0 ? "1" : "0"));
        System.out.flush();
        System.exit(exitCode);
    }
}

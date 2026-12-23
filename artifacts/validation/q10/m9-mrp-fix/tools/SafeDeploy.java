import java.lang.reflect.Field;
import com.qnx.bbt.deploy.Deploy;

public class SafeDeploy extends Deploy {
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

    private void setPasswordFromEnv() {
        String pw = System.getenv("Q10_PASSWORD");
        if (pw == null || pw.length() == 0)
            throw new IllegalStateException("Q10_PASSWORD environment variable not supplied");
        passwordValue = pw;
    }

    private void clearPassword() {
        passwordValue = null;
        try {
            Field f = Deploy.class.getDeclaredField("password");
            f.setAccessible(true);
            f.set(this, null);
        } catch (Exception ignored) {
        }
    }

    private static void sleepQuiet(long ms) {
        try { Thread.sleep(ms); } catch (InterruptedException e) { }
    }

    private static void waitGate(String gatePath, long timeoutMs) {
        if (gatePath == null || gatePath.length() == 0)
            return;
        java.io.File gate = new java.io.File(gatePath);
        long deadline = System.currentTimeMillis() + timeoutMs;
        while (System.currentTimeMillis() < deadline) {
            if (gate.exists())
                return;
            sleepQuiet(250);
        }
    }

    public static void main(String[] args) {
        if (args.length < 3) {
            System.err.println("usage: SafeDeploy HOST BAR GATE_FILE [WAIT_MS]");
            System.exit(2);
        }
        String host = args[0];
        String bar = args[1];
        String gate = args[2];
        long waitMs = args.length > 3 ? Long.parseLong(args[3]) : 60000L;
        SafeDeploy d = new SafeDeploy();
        d.setUseMemoryCookieStore(true);
        try {
            d.setPasswordFromEnv();
        } catch (Exception e) {
            System.out.println("M9_DEPLOY_PASSWORD_ENV=missing");
            System.exit(3);
        }
        System.out.println("M9_DEPLOY_PASSWORD_ENV=supplied");
        System.out.flush();
        int overall = 0;
        boolean installed = false;

        try {
            String[][] steps = new String[][] {
                {"install", "-installApp", "-devMode", "-device", host, "-package", bar},
                {"launch", "-launchApp", "-device", host, "-package", bar},
            };
            for (String[] step : steps) {
                String label = step[0];
                String[] cmd = new String[step.length - 1];
                System.arraycopy(step, 1, cmd, 0, cmd.length);
                System.out.println("M9_DEPLOY_STEP_BEGIN=" + label);
                System.out.flush();
                try {
                    d.run(cmd);
                    System.out.println("M9_DEPLOY_STEP_RC=" + label + ":0");
                    if (label.equals("install"))
                        installed = true;
                } catch (Throwable t) {
                    overall = 1;
                    System.out.println("M9_DEPLOY_STEP_RC=" + label + ":1");
                    System.out.println("M9_DEPLOY_STEP_ERROR=" + label + ":" + t.getClass().getSimpleName());
                    System.out.flush();
                    if (label.equals("install"))
                        break;
                }
                System.out.flush();
            }

            if (installed) {
                System.out.println("M9_DEPLOY_OBSERVE_READY");
                System.out.flush();
                waitGate(gate, waitMs);
                System.out.println("M9_DEPLOY_OBSERVE_DONE");
                System.out.flush();

                String[][] cleanup = new String[][] {
                    {"terminate", "-terminateApp", "-device", host, "-package", bar},
                    {"uninstall", "-uninstallApp", "-devMode", "-device", host, "-package", bar},
                };
                for (String[] step : cleanup) {
                    String label = step[0];
                    String[] cmd = new String[step.length - 1];
                    System.arraycopy(step, 1, cmd, 0, cmd.length);
                    System.out.println("M9_DEPLOY_STEP_BEGIN=" + label);
                    System.out.flush();
                    try {
                        d.run(cmd);
                        System.out.println("M9_DEPLOY_STEP_RC=" + label + ":0");
                    } catch (Throwable t) {
                        System.out.println("M9_DEPLOY_STEP_RC=" + label + ":1");
                        System.out.println("M9_DEPLOY_STEP_ERROR=" + label + ":" + t.getClass().getSimpleName());
                    }
                    System.out.flush();
                }
            }
        } finally {
            d.clearPassword();
        }
        System.out.println("M9_DEPLOY_DONE=" + (overall == 0 ? "1" : "0"));
        System.out.flush();
        System.exit(overall);
    }
}

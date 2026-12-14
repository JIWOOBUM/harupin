package io.github.jiwoobum.harupin;

import android.Manifest;
import android.app.Activity;
import android.content.ActivityNotFoundException;
import android.content.ClipData;
import android.content.ClipboardManager;
import android.content.ContentValues;
import android.content.Intent;
import android.content.pm.PackageManager;
import android.content.res.Configuration;
import android.graphics.Bitmap;
import android.net.Uri;
import android.os.Build;
import android.os.Bundle;
import android.os.Environment;
import android.os.PowerManager;
import android.provider.MediaStore;
import android.provider.Settings;
import android.webkit.GeolocationPermissions;
import android.webkit.JavascriptInterface;
import android.webkit.ValueCallback;
import android.webkit.WebChromeClient;
import android.webkit.WebResourceRequest;
import android.webkit.WebSettings;
import android.webkit.WebView;
import android.webkit.WebViewClient;
import android.widget.FrameLayout;
import android.window.OnBackInvokedDispatcher;

import androidx.core.content.ContextCompat;
import androidx.core.graphics.Insets;
import androidx.core.view.ViewCompat;
import androidx.core.view.WindowCompat;
import androidx.core.view.WindowInsetsCompat;
import androidx.core.view.WindowInsetsControllerCompat;

import org.json.JSONObject;

import java.io.File;
import java.io.FileOutputStream;
import java.io.OutputStream;
import java.nio.charset.StandardCharsets;

/**
 * 하루핀 웹 화면(jiwoobum.github.io/harupin)을 그대로 띄우고,
 * 웹에서는 못 하는 일(닫아 둬도 발자국 기록, 걷기·차 구분, 걸음 수)을 HarupinNative로 이어 준다.
 */
public class MainActivity extends Activity {
    static final String HOST = "jiwoobum.github.io";
    static final String HOME = "https://" + HOST + "/harupin/";
    private static final int REQ_PERM = 11;
    private static final int REQ_FILE = 12;
    private static final int REQ_GEO = 13;

    private FrameLayout root;
    private WebView web;
    private volatile boolean trusted = false;
    private ValueCallback<Uri[]> fileCb;
    private GeolocationPermissions.Callback geoCb;
    private String geoOrigin;
    private String pendingPerm = "";

    @Override
    protected void onCreate(Bundle b) {
        super.onCreate(b);
        WindowCompat.setDecorFitsSystemWindows(getWindow(), false);
        root = new FrameLayout(this);
        web = new WebView(this);
        root.addView(web, new FrameLayout.LayoutParams(FrameLayout.LayoutParams.MATCH_PARENT, FrameLayout.LayoutParams.MATCH_PARENT));
        setContentView(root);
        ViewCompat.setOnApplyWindowInsetsListener(root, (v, ins) -> {
            Insets g = ins.getInsets(WindowInsetsCompat.Type.systemBars() | WindowInsetsCompat.Type.displayCutout() | WindowInsetsCompat.Type.ime());
            v.setPadding(g.left, g.top, g.right, g.bottom);
            return WindowInsetsCompat.CONSUMED;
        });
        paintBars();

        WebSettings s = web.getSettings();
        s.setJavaScriptEnabled(true);
        s.setDomStorageEnabled(true);
        s.setDatabaseEnabled(true);
        s.setGeolocationEnabled(true);
        s.setUserAgentString(s.getUserAgentString() + " HarupinApp/" + BuildConfig.VERSION_NAME);
        web.addJavascriptInterface(new Bridge(), "HarupinNative");
        web.setWebViewClient(new WebViewClient() {
            @Override
            public boolean shouldOverrideUrlLoading(WebView v, WebResourceRequest r) {
                Uri u = r.getUrl();
                if (ours(u)) return false;
                external(u.toString());
                return true;
            }

            @Override
            public void onPageStarted(WebView v, String url, Bitmap fav) {
                trusted = url != null && ours(Uri.parse(url));
            }
        });
        web.setWebChromeClient(new WebChromeClient() {
            @Override
            public void onGeolocationPermissionsShowPrompt(String origin, GeolocationPermissions.Callback cb) {
                if (origin == null || !origin.contains(HOST)) {
                    cb.invoke(origin, false, false);
                    return;
                }
                if (hasLoc()) {
                    cb.invoke(origin, true, false);
                    return;
                }
                geoCb = cb;
                geoOrigin = origin;
                requestPermissions(new String[]{Manifest.permission.ACCESS_FINE_LOCATION, Manifest.permission.ACCESS_COARSE_LOCATION}, REQ_GEO);
            }

            @Override
            public boolean onShowFileChooser(WebView v, ValueCallback<Uri[]> cb, FileChooserParams p) {
                if (fileCb != null) fileCb.onReceiveValue(null);
                fileCb = cb;
                try {
                    startActivityForResult(p.createIntent(), REQ_FILE);
                } catch (ActivityNotFoundException e) {
                    fileCb = null;
                    return false;
                }
                return true;
            }
        });
        if (Build.VERSION.SDK_INT >= 33) {
            getOnBackInvokedDispatcher().registerOnBackInvokedCallback(OnBackInvokedDispatcher.PRIORITY_DEFAULT, this::back);
        }
        web.loadUrl(urlFor(getIntent()));
        if (Prefs.track(this) && hasLoc()) startTrack();
    }

    private boolean isNight() {
        return (getResources().getConfiguration().uiMode & Configuration.UI_MODE_NIGHT_MASK) == Configuration.UI_MODE_NIGHT_YES;
    }

    private void paintBars() {
        boolean night = isNight();
        root.setBackgroundColor(night ? 0xFF0F1629 : 0xFFFBF7F2);
        WindowInsetsControllerCompat c = WindowCompat.getInsetsController(getWindow(), root);
        c.setAppearanceLightStatusBars(!night);
        c.setAppearanceLightNavigationBars(!night);
    }

    @Override
    public void onConfigurationChanged(Configuration cfg) {
        super.onConfigurationChanged(cfg);
        paintBars();
    }

    private void back() {
        web.evaluateJavascript("(window.__hpBack&&window.__hpBack())?'1':'0'", v -> {
            if (v != null && v.contains("1")) return;
            if (web.canGoBack()) web.goBack();
            else finish();
        });
    }

    @Override
    @SuppressWarnings("deprecation")
    public void onBackPressed() {
        back();
    }

    private static boolean ours(Uri u) {
        return u != null && "https".equals(u.getScheme()) && HOST.equalsIgnoreCase(u.getHost())
                && u.getPath() != null && u.getPath().startsWith("/harupin");
    }

    private String urlFor(Intent i) {
        Uri d = i == null ? null : i.getData();
        if (d != null && "harupin".equals(d.getScheme())) {
            // 크롬의 하루핀에서 '앱으로 옮기기'를 누르면 harupin://open?k=..&u=..&m=.. 로 들어온다 → 웹이 읽는 #k=.. 꼴로 바꿔 연다
            String frag = d.getEncodedFragment();
            if (frag == null || frag.isEmpty()) frag = d.getEncodedQuery();
            if (frag != null && !frag.isEmpty()) return HOME + "#" + frag;
        }
        return HOME;
    }

    @Override
    protected void onNewIntent(Intent i) {
        super.onNewIntent(i);
        setIntent(i);
        Uri d = i.getData();
        if (d != null && "harupin".equals(d.getScheme()) && (d.getEncodedFragment() != null || d.getEncodedQuery() != null)) {
            // 이미 열린 화면에 #만 바꾸면 새로 읽지 않으므로, 주소를 살짝 바꿔 처음부터 다시 연다 (수첩 연결이 바로 적용되게)
            String u = urlFor(i);
            int k = u.indexOf('#');
            web.loadUrl(k > 0 ? HOME + "?t=" + System.currentTimeMillis() + u.substring(k) : u);
        }
    }

    private void external(String url) {
        try {
            Intent it = url.startsWith("intent:") ? Intent.parseUri(url, Intent.URI_INTENT_SCHEME) : new Intent(Intent.ACTION_VIEW, Uri.parse(url));
            it.addCategory(Intent.CATEGORY_BROWSABLE);
            it.setComponent(null);
            it.setSelector(null);
            startActivity(it);
        } catch (Exception e) {
            if (url.startsWith("intent:")) {
                try {
                    String fb = Intent.parseUri(url, Intent.URI_INTENT_SCHEME).getStringExtra("browser_fallback_url");
                    if (fb != null) startActivity(new Intent(Intent.ACTION_VIEW, Uri.parse(fb)));
                } catch (Exception ignored) {
                }
            }
        }
    }

    /* ---------- 권한 ---------- */

    private boolean has(String p) {
        return checkSelfPermission(p) == PackageManager.PERMISSION_GRANTED;
    }

    private boolean hasLoc() {
        return has(Manifest.permission.ACCESS_FINE_LOCATION) || has(Manifest.permission.ACCESS_COARSE_LOCATION);
    }

    private boolean hasBg() {
        return Build.VERSION.SDK_INT < 29 || has(Manifest.permission.ACCESS_BACKGROUND_LOCATION);
    }

    private boolean hasAct() {
        return Build.VERSION.SDK_INT < 29 || has(Manifest.permission.ACTIVITY_RECOGNITION);
    }

    private boolean hasNotif() {
        return Build.VERSION.SDK_INT < 33 || has(Manifest.permission.POST_NOTIFICATIONS);
    }

    private boolean hasHealth() {
        return Build.VERSION.SDK_INT >= 34 && has("android.permission.health.READ_STEPS");
    }

    private boolean batteryOk() {
        PowerManager pm = getSystemService(PowerManager.class);
        return pm != null && pm.isIgnoringBatteryOptimizations(getPackageName());
    }

    private void startTrack() {
        try {
            ContextCompat.startForegroundService(this, new Intent(this, TrackService.class));
        } catch (Exception ignored) {
        }
    }

    private void stopTrack() {
        stopService(new Intent(this, TrackService.class));
    }

    private void askPerm(String which) {
        pendingPerm = which;
        switch (which) {
            case "loc":
                requestPermissions(new String[]{Manifest.permission.ACCESS_FINE_LOCATION, Manifest.permission.ACCESS_COARSE_LOCATION}, REQ_PERM);
                break;
            case "bg":
                if (!hasLoc()) {
                    askPerm("loc");
                    return;
                }
                if (Build.VERSION.SDK_INT >= 29) requestPermissions(new String[]{Manifest.permission.ACCESS_BACKGROUND_LOCATION}, REQ_PERM);
                else report(which);
                break;
            case "act":
                if (Build.VERSION.SDK_INT >= 29) requestPermissions(new String[]{Manifest.permission.ACTIVITY_RECOGNITION}, REQ_PERM);
                else report(which);
                break;
            case "notif":
                if (Build.VERSION.SDK_INT >= 33) requestPermissions(new String[]{Manifest.permission.POST_NOTIFICATIONS}, REQ_PERM);
                else report(which);
                break;
            case "health":
                if (Build.VERSION.SDK_INT >= 34) {
                    requestPermissions(new String[]{"android.permission.health.READ_STEPS", "android.permission.health.READ_DISTANCE"}, REQ_PERM);
                } else report(which);
                break;
            case "battery":
                try {
                    startActivity(new Intent(Settings.ACTION_REQUEST_IGNORE_BATTERY_OPTIMIZATIONS, Uri.parse("package:" + getPackageName())));
                } catch (Exception e) {
                    openAppSettings();
                }
                break;
            case "app":
                openAppSettings();
                break;
            case "hc":
                openHealthConnect();
                break;
            default:
                report(which);
        }
    }

    private void openAppSettings() {
        try {
            startActivity(new Intent(Settings.ACTION_APPLICATION_DETAILS_SETTINGS, Uri.parse("package:" + getPackageName())));
        } catch (Exception ignored) {
        }
    }

    private void openHealthConnect() {
        try {
            Intent i = Build.VERSION.SDK_INT >= 34
                    ? new Intent("android.health.connect.action.MANAGE_HEALTH_PERMISSIONS").putExtra(Intent.EXTRA_PACKAGE_NAME, getPackageName())
                    : new Intent("androidx.health.ACTION_HEALTH_CONNECT_SETTINGS");
            startActivity(i);
        } catch (Exception e) {
            openAppSettings();
        }
    }

    private void report(String which) {
        emit("perm", which, info());
    }

    @Override
    public void onRequestPermissionsResult(int code, String[] perms, int[] res) {
        super.onRequestPermissionsResult(code, perms, res);
        if (code == REQ_GEO && geoCb != null) {
            geoCb.invoke(geoOrigin, hasLoc(), false);
            geoCb = null;
        }
        if (Prefs.track(this) && hasLoc()) startTrack();
        if (code == REQ_PERM) report(pendingPerm);
    }

    @Override
    protected void onActivityResult(int code, int result, Intent data) {
        super.onActivityResult(code, result, data);
        if (code == REQ_FILE && fileCb != null) {
            fileCb.onReceiveValue(WebChromeClient.FileChooserParams.parseResult(result, data));
            fileCb = null;
        }
    }

    @Override
    protected void onResume() {
        super.onResume();
        web.onResume();
        if (Prefs.track(this) && hasLoc() && TrackService.instance == null) startTrack();
        emit("resume", "", info());
    }

    @Override
    protected void onPause() {
        web.onPause();
        super.onPause();
    }

    /* ---------- 웹으로 보내기 ---------- */

    private String info() {
        try {
            JSONObject o = new JSONObject();
            o.put("v", BuildConfig.VERSION_NAME);
            o.put("code", BuildConfig.VERSION_CODE);
            o.put("sdk", Build.VERSION.SDK_INT);
            o.put("maker", Build.MANUFACTURER);
            o.put("track", Prefs.track(this));
            o.put("running", TrackService.instance != null);
            o.put("loc", hasLoc());
            o.put("fine", has(Manifest.permission.ACCESS_FINE_LOCATION));
            o.put("bg", hasBg());
            o.put("act", hasAct());
            o.put("notif", hasNotif());
            o.put("healthOk", Build.VERSION.SDK_INT >= 34);
            o.put("health", hasHealth());
            o.put("battery", batteryOk());
            return o.toString();
        } catch (Exception e) {
            return "{}";
        }
    }

    private void emit(String type, String a, String json) {
        String js = "window.__hpNative&&window.__hpNative(" + JSONObject.quote(type) + "," + JSONObject.quote(a == null ? "" : a) + "," + (json == null ? "null" : json) + ")";
        runOnUiThread(() -> web.evaluateJavascript(js, null));
    }

    private boolean saveFile(String name, String mime, String content) {
        byte[] data = content.getBytes(StandardCharsets.UTF_8);
        try {
            if (Build.VERSION.SDK_INT >= 29) {
                ContentValues v = new ContentValues();
                v.put(MediaStore.MediaColumns.DISPLAY_NAME, name);
                v.put(MediaStore.MediaColumns.MIME_TYPE, mime);
                v.put(MediaStore.MediaColumns.RELATIVE_PATH, Environment.DIRECTORY_DOWNLOADS + "/하루핀");
                Uri u = getContentResolver().insert(MediaStore.Downloads.EXTERNAL_CONTENT_URI, v);
                if (u == null) return false;
                try (OutputStream os = getContentResolver().openOutputStream(u)) {
                    if (os == null) return false;
                    os.write(data);
                }
                return true;
            }
            File d = getExternalFilesDir(Environment.DIRECTORY_DOWNLOADS);
            if (d == null) return false;
            try (FileOutputStream os = new FileOutputStream(new File(d, name))) {
                os.write(data);
            }
            return true;
        } catch (Exception e) {
            return false;
        }
    }

    /** 웹 화면에서 window.HarupinNative 로 부르는 다리. 하루핀 주소에서 열렸을 때만 답한다. */
    final class Bridge {
        @JavascriptInterface
        public String info() {
            return trusted ? MainActivity.this.info() : "{}";
        }

        @JavascriptInterface
        public String points(double from, double to) {
            if (!trusted) return "{\"pts\":[],\"acts\":[]}";
            return PointStore.range(MainActivity.this, (long) from, (long) to);
        }

        @JavascriptInterface
        public void track(boolean on) {
            if (!trusted) return;
            Prefs.setTrack(MainActivity.this, on);
            runOnUiThread(() -> {
                if (on) {
                    if (hasLoc()) startTrack();
                    else askPerm("loc");
                } else stopTrack();
                report("track");
            });
        }

        @JavascriptInterface
        public void perm(String which) {
            if (!trusted || which == null) return;
            runOnUiThread(() -> askPerm(which));
        }

        @JavascriptInterface
        public void steps(String date, String id) {
            if (!trusted) return;
            if (Build.VERSION.SDK_INT < 34) {
                emit("steps", id, "{\"ok\":false,\"why\":\"sdk\"}");
                return;
            }
            if (!hasHealth()) {
                emit("steps", id, "{\"ok\":false,\"why\":\"perm\"}");
                return;
            }
            runOnUiThread(() -> {
                try {
                    Health.day(MainActivity.this, date, getMainExecutor(), j -> emit("steps", id, j));
                } catch (Throwable t) {
                    emit("steps", id, "{\"ok\":false,\"why\":\"err\"}");
                }
            });
        }

        @JavascriptInterface
        public boolean save(String name, String mime, String content) {
            return trusted && name != null && content != null && saveFile(name, mime == null ? "text/plain" : mime, content);
        }

        @JavascriptInterface
        public void copy(String text) {
            if (!trusted || text == null) return;
            runOnUiThread(() -> {
                ClipboardManager cm = getSystemService(ClipboardManager.class);
                if (cm != null) cm.setPrimaryClip(ClipData.newPlainText("하루핀", text));
            });
        }

        @JavascriptInterface
        public void open(String url) {
            if (!trusted || url == null) return;
            runOnUiThread(() -> external(url));
        }

        @JavascriptInterface
        public void wipe() {
            if (trusted) PointStore.clear(MainActivity.this);
        }
    }
}

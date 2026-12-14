package io.github.jiwoobum.harupin;

import android.content.Context;
import android.content.SharedPreferences;
import android.content.pm.PackageManager;

/** 이 휴대폰에만 남는 작은 설정: 발자국 기록 켬/끔, 마지막으로 알아낸 움직임(걷기·차 등). */
final class Prefs {
    private Prefs() { }

    private static SharedPreferences p(Context c) {
        return c.getSharedPreferences("hp", Context.MODE_PRIVATE);
    }

    static boolean has(Context c, String perm) {
        return c.checkSelfPermission(perm) == PackageManager.PERMISSION_GRANTED;
    }

    static boolean track(Context c) {
        return p(c).getBoolean("track", false);
    }

    static void setTrack(Context c, boolean on) {
        p(c).edit().putBoolean("track", on).apply();
    }

    static String act(Context c) {
        return p(c).getString("act", "U");
    }

    static void setAct(Context c, String a, long t) {
        p(c).edit().putString("act", a).putLong("actAt", t).apply();
    }
}

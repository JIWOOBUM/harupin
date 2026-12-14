package io.github.jiwoobum.harupin;

import android.Manifest;
import android.content.BroadcastReceiver;
import android.content.Context;
import android.content.Intent;
import android.os.Build;

import androidx.core.content.ContextCompat;

/** 휴대폰을 다시 켜거나 앱을 업데이트한 뒤에도 발자국 기록을 이어 간다. */
public class BootReceiver extends BroadcastReceiver {
    @Override
    public void onReceive(Context c, Intent intent) {
        if (!Prefs.track(c)) return;
        if (!Prefs.has(c, Manifest.permission.ACCESS_FINE_LOCATION) && !Prefs.has(c, Manifest.permission.ACCESS_COARSE_LOCATION)) return;
        if (Build.VERSION.SDK_INT >= 29 && !Prefs.has(c, Manifest.permission.ACCESS_BACKGROUND_LOCATION)) return;
        try {
            ContextCompat.startForegroundService(c, new Intent(c, TrackService.class));
        } catch (Exception ignored) {
        }
    }
}

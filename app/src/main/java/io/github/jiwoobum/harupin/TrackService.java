package io.github.jiwoobum.harupin;

import android.Manifest;
import android.app.Notification;
import android.app.NotificationChannel;
import android.app.NotificationManager;
import android.app.PendingIntent;
import android.app.Service;
import android.content.Intent;
import android.content.pm.ServiceInfo;
import android.location.Location;
import android.os.Build;
import android.os.IBinder;
import android.os.Looper;

import androidx.core.app.NotificationCompat;

import com.google.android.gms.location.ActivityRecognition;
import com.google.android.gms.location.ActivityTransition;
import com.google.android.gms.location.ActivityTransitionRequest;
import com.google.android.gms.location.DetectedActivity;
import com.google.android.gms.location.FusedLocationProviderClient;
import com.google.android.gms.location.LocationCallback;
import com.google.android.gms.location.LocationRequest;
import com.google.android.gms.location.LocationResult;
import com.google.android.gms.location.LocationServices;
import com.google.android.gms.location.Priority;

import java.util.ArrayList;
import java.util.List;

/** 하루핀을 닫아 두어도 움직일 때 다닌 길을 적는 서비스. 가만히 있을 땐 위치를 드물게 본다. */
public class TrackService extends Service {
    static volatile TrackService instance;
    private static final String CH = "track";
    private FusedLocationProviderClient fused;
    private LocationCallback cb;
    private PendingIntent actPi;
    private String mode = "";
    private long lastPruned = 0L;

    @Override
    public void onCreate() {
        super.onCreate();
        instance = this;
        fused = LocationServices.getFusedLocationProviderClient(this);
        cb = new LocationCallback() {
            @Override
            public void onLocationResult(LocationResult r) {
                for (Location l : r.getLocations()) {
                    PointStore.add(TrackService.this, l.getTime(), l.getLatitude(), l.getLongitude(),
                            l.hasAccuracy() ? l.getAccuracy() : 999f, l.hasSpeed() ? l.getSpeed() : -1f, Prefs.act(TrackService.this));
                }
            }
        };
    }

    @Override
    public int onStartCommand(Intent intent, int flags, int startId) {
        if (!startFg()) {
            stopSelf();
            return START_NOT_STICKY;
        }
        if (!Prefs.has(this, Manifest.permission.ACCESS_FINE_LOCATION) && !Prefs.has(this, Manifest.permission.ACCESS_COARSE_LOCATION)) {
            stopSelf();
            return START_NOT_STICKY;
        }
        mode = "";
        applyMode(Prefs.act(this));
        watchActivity();
        long now = System.currentTimeMillis();
        if (now - lastPruned > 6 * 3600_000L) {
            lastPruned = now;
            PointStore.prune(this, 62);
        }
        return START_STICKY;
    }

    private boolean startFg() {
        NotificationManager nm = getSystemService(NotificationManager.class);
        if (nm != null && nm.getNotificationChannel(CH) == null) {
            NotificationChannel ch = new NotificationChannel(CH, "발자국 기록", NotificationManager.IMPORTANCE_LOW);
            ch.setDescription("하루핀이 다닌 길을 기록하는 동안 보이는 알림");
            ch.setShowBadge(false);
            nm.createNotificationChannel(ch);
        }
        Intent open = new Intent(this, MainActivity.class).addFlags(Intent.FLAG_ACTIVITY_SINGLE_TOP);
        PendingIntent pi = PendingIntent.getActivity(this, 0, open, PendingIntent.FLAG_UPDATE_CURRENT | PendingIntent.FLAG_IMMUTABLE);
        Notification n = new NotificationCompat.Builder(this, CH)
                .setSmallIcon(R.drawable.ic_stat)
                .setContentTitle("하루핀이 발자국을 기록하고 있어요")
                .setContentText("다닌 길과 걷기·차 타기를 이 휴대폰에만 남겨요")
                .setOngoing(true)
                .setPriority(NotificationCompat.PRIORITY_LOW)
                .setCategory(NotificationCompat.CATEGORY_SERVICE)
                .setContentIntent(pi)
                .build();
        try {
            if (Build.VERSION.SDK_INT >= 29) startForeground(7, n, ServiceInfo.FOREGROUND_SERVICE_TYPE_LOCATION);
            else startForeground(7, n);
            return true;
        } catch (Exception e) {
            return false;
        }
    }

    void applyMode(String act) {
        String m = "S".equals(act) ? "still" : "move";
        if (m.equals(mode)) return;
        mode = m;
        LocationRequest req = "still".equals(m)
                ? new LocationRequest.Builder(Priority.PRIORITY_BALANCED_POWER_ACCURACY, 5 * 60_000L).setMinUpdateDistanceMeters(60f).build()
                : new LocationRequest.Builder(Priority.PRIORITY_HIGH_ACCURACY, 40_000L).setMinUpdateIntervalMillis(15_000L).setMinUpdateDistanceMeters(20f).build();
        try {
            fused.removeLocationUpdates(cb);
            fused.requestLocationUpdates(req, cb, Looper.getMainLooper());
        } catch (SecurityException ignored) {
        }
    }

    private void watchActivity() {
        if (Build.VERSION.SDK_INT >= 29 && !Prefs.has(this, Manifest.permission.ACTIVITY_RECOGNITION)) return;
        int[] types = {DetectedActivity.WALKING, DetectedActivity.RUNNING, DetectedActivity.ON_BICYCLE, DetectedActivity.IN_VEHICLE, DetectedActivity.STILL};
        List<ActivityTransition> list = new ArrayList<>();
        for (int t : types) {
            list.add(new ActivityTransition.Builder().setActivityType(t).setActivityTransition(ActivityTransition.ACTIVITY_TRANSITION_ENTER).build());
        }
        int fl = PendingIntent.FLAG_UPDATE_CURRENT | (Build.VERSION.SDK_INT >= 31 ? PendingIntent.FLAG_MUTABLE : 0);
        actPi = PendingIntent.getBroadcast(this, 1, new Intent(this, ActivityReceiver.class), fl);
        try {
            ActivityRecognition.getClient(this).requestActivityTransitionUpdates(new ActivityTransitionRequest(list), actPi);
        } catch (SecurityException ignored) {
        }
    }

    void onActivity(String act) {
        applyMode(act);
    }

    @Override
    public void onDestroy() {
        try {
            fused.removeLocationUpdates(cb);
        } catch (Exception ignored) {
        }
        if (actPi != null) {
            try {
                ActivityRecognition.getClient(this).removeActivityTransitionUpdates(actPi);
            } catch (Exception ignored) {
            }
        }
        instance = null;
        super.onDestroy();
    }

    @Override
    public IBinder onBind(Intent intent) {
        return null;
    }
}

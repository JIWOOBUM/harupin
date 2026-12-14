package io.github.jiwoobum.harupin;

import android.content.BroadcastReceiver;
import android.content.Context;
import android.content.Intent;
import android.os.SystemClock;

import com.google.android.gms.location.ActivityTransition;
import com.google.android.gms.location.ActivityTransitionEvent;
import com.google.android.gms.location.ActivityTransitionResult;
import com.google.android.gms.location.DetectedActivity;

/** 휴대폰이 알려 주는 움직임 바뀜(걷기 시작, 차에 탐, 멈춤)을 받아 적는다. */
public class ActivityReceiver extends BroadcastReceiver {
    @Override
    public void onReceive(Context c, Intent intent) {
        if (!ActivityTransitionResult.hasResult(intent)) return;
        ActivityTransitionResult r = ActivityTransitionResult.extractResult(intent);
        if (r == null) return;
        for (ActivityTransitionEvent e : r.getTransitionEvents()) {
            if (e.getTransitionType() != ActivityTransition.ACTIVITY_TRANSITION_ENTER) continue;
            String a = code(e.getActivityType());
            long t = System.currentTimeMillis() - (SystemClock.elapsedRealtimeNanos() - e.getElapsedRealTimeNanos()) / 1_000_000L;
            Prefs.setAct(c, a, t);
            PointStore.act(c, t, a);
            TrackService s = TrackService.instance;
            if (s != null) s.onActivity(a);
        }
    }

    static String code(int type) {
        switch (type) {
            case DetectedActivity.WALKING:
            case DetectedActivity.ON_FOOT:
                return "W";
            case DetectedActivity.RUNNING:
                return "R";
            case DetectedActivity.ON_BICYCLE:
                return "B";
            case DetectedActivity.IN_VEHICLE:
                return "V";
            case DetectedActivity.STILL:
                return "S";
            default:
                return "U";
        }
    }
}

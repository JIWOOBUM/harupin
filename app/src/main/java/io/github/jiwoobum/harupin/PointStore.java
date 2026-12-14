package io.github.jiwoobum.harupin;

import android.content.Context;

import java.io.BufferedReader;
import java.io.File;
import java.io.FileReader;
import java.io.FileWriter;
import java.io.IOException;
import java.text.SimpleDateFormat;
import java.util.Calendar;
import java.util.Date;
import java.util.Locale;

/**
 * 다닌 길을 날짜별 파일에 한 줄씩 적는다 (이 휴대폰 안에만).
 * 점: [시각ms, 위도, 경도, 정확도m, 속도m/s(-1=모름), 움직임]  움직임: W 걷기 R 뛰기 B 자전거 V 차 S 가만히 U 모름
 * 움직임 바뀜: [시각ms, 움직임]
 */
final class PointStore {
    private static final Object LOCK = new Object();

    private PointStore() { }

    private static File dir(Context c) {
        File d = new File(c.getFilesDir(), "points");
        if (!d.isDirectory()) d.mkdirs();
        return d;
    }

    static String day(long t) {
        return new SimpleDateFormat("yyyy-MM-dd", Locale.US).format(new Date(t));
    }

    static void add(Context c, long t, double lat, double lng, float acc, float speed, String act) {
        String line = String.format(Locale.US, "[%d,%.6f,%.6f,%d,%.1f,\"%s\"]\n", t, lat, lng, Math.round(acc), speed, act);
        append(c, day(t) + ".jsonl", line);
    }

    static void act(Context c, long t, String act) {
        append(c, day(t) + ".act", String.format(Locale.US, "[%d,\"%s\"]\n", t, act));
    }

    private static void append(Context c, String name, String line) {
        synchronized (LOCK) {
            try (FileWriter w = new FileWriter(new File(dir(c), name), true)) {
                w.write(line);
            } catch (IOException ignored) {
            }
        }
    }

    /** from 이상 to 미만의 점과 움직임 바뀜을 JSON 한 덩어리로. */
    static String range(Context c, long from, long to) {
        StringBuilder pts = new StringBuilder();
        StringBuilder acts = new StringBuilder();
        Calendar cal = Calendar.getInstance();
        cal.setTimeInMillis(from);
        cal.set(Calendar.HOUR_OF_DAY, 0);
        cal.set(Calendar.MINUTE, 0);
        cal.set(Calendar.SECOND, 0);
        cal.set(Calendar.MILLISECOND, 0);
        int guard = 0;
        synchronized (LOCK) {
            while (cal.getTimeInMillis() < to && guard++ < 70) {
                String d = day(cal.getTimeInMillis());
                read(new File(dir(c), d + ".jsonl"), from, to, pts);
                read(new File(dir(c), d + ".act"), from, to, acts);
                cal.add(Calendar.DAY_OF_MONTH, 1);
            }
        }
        return "{\"pts\":[" + pts + "],\"acts\":[" + acts + "]}";
    }

    private static void read(File f, long from, long to, StringBuilder out) {
        if (!f.isFile()) return;
        try (BufferedReader r = new BufferedReader(new FileReader(f))) {
            String line;
            while ((line = r.readLine()) != null) {
                if (line.length() < 5 || line.charAt(0) != '[' || !line.endsWith("]")) continue;
                int k = line.indexOf(',');
                if (k < 2) continue;
                long t;
                try {
                    t = Long.parseLong(line.substring(1, k));
                } catch (NumberFormatException e) {
                    continue;
                }
                if (t < from || t >= to) continue;
                if (out.length() > 0) out.append(',');
                out.append(line);
            }
        } catch (IOException ignored) {
        }
    }

    static void prune(Context c, int keepDays) {
        String cut = day(System.currentTimeMillis() - keepDays * 86_400_000L);
        File[] fs = dir(c).listFiles();
        if (fs == null) return;
        synchronized (LOCK) {
            for (File f : fs) {
                String n = f.getName();
                if (n.length() >= 10 && n.substring(0, 10).compareTo(cut) < 0) f.delete();
            }
        }
    }

    static void clear(Context c) {
        File[] fs = dir(c).listFiles();
        if (fs == null) return;
        synchronized (LOCK) {
            for (File f : fs) f.delete();
        }
    }
}

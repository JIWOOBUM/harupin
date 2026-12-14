package io.github.jiwoobum.harupin;

import android.content.Context;
import android.health.connect.AggregateRecordsRequest;
import android.health.connect.AggregateRecordsResponse;
import android.health.connect.HealthConnectException;
import android.health.connect.HealthConnectManager;
import android.health.connect.TimeInstantRangeFilter;
import android.health.connect.datatypes.DistanceRecord;
import android.health.connect.datatypes.StepsRecord;
import android.health.connect.datatypes.units.Length;
import android.os.OutcomeReceiver;

import java.time.Instant;
import java.time.LocalDate;
import java.time.ZoneId;
import java.util.concurrent.Executor;

/** 헬스 커넥트(안드로이드 14 이상)에서 그날 걸음 수와 걸은 거리를 읽는다. 삼성 헬스가 헬스 커넥트에 넣은 값도 함께. */
final class Health {
    interface Done {
        void done(String json);
    }

    private Health() { }

    static void day(Context c, String date, Executor ex, Done done) {
        HealthConnectManager hc = c.getSystemService(HealthConnectManager.class);
        if (hc == null) {
            done.done("{\"ok\":false,\"why\":\"none\"}");
            return;
        }
        LocalDate d;
        try {
            d = LocalDate.parse(date);
        } catch (Exception e) {
            done.done("{\"ok\":false,\"why\":\"date\"}");
            return;
        }
        ZoneId z = ZoneId.systemDefault();
        Instant a = d.atStartOfDay(z).toInstant();
        Instant b = d.plusDays(1).atStartOfDay(z).toInstant();
        TimeInstantRangeFilter f = new TimeInstantRangeFilter.Builder().setStartTime(a).setEndTime(b).build();
        AggregateRecordsRequest<Long> rs = new AggregateRecordsRequest.Builder<Long>(f).addAggregationType(StepsRecord.STEPS_COUNT_TOTAL).build();
        hc.aggregate(rs, ex, new OutcomeReceiver<AggregateRecordsResponse<Long>, HealthConnectException>() {
            @Override
            public void onResult(AggregateRecordsResponse<Long> r) {
                Long steps = r.get(StepsRecord.STEPS_COUNT_TOTAL);
                distance(hc, f, ex, steps == null ? 0L : steps, done);
            }

            @Override
            public void onError(HealthConnectException e) {
                done.done("{\"ok\":false,\"why\":\"err\",\"code\":" + e.getErrorCode() + "}");
            }
        });
    }

    private static void distance(HealthConnectManager hc, TimeInstantRangeFilter f, Executor ex, long steps, Done done) {
        AggregateRecordsRequest<Length> rd = new AggregateRecordsRequest.Builder<Length>(f).addAggregationType(DistanceRecord.DISTANCE_TOTAL).build();
        hc.aggregate(rd, ex, new OutcomeReceiver<AggregateRecordsResponse<Length>, HealthConnectException>() {
            @Override
            public void onResult(AggregateRecordsResponse<Length> r) {
                Length l = r.get(DistanceRecord.DISTANCE_TOTAL);
                done.done("{\"ok\":true,\"steps\":" + steps + ",\"m\":" + (l == null ? -1 : Math.round(l.getInMeters())) + "}");
            }

            @Override
            public void onError(HealthConnectException e) {
                done.done("{\"ok\":true,\"steps\":" + steps + ",\"m\":-1}");
            }
        });
    }
}

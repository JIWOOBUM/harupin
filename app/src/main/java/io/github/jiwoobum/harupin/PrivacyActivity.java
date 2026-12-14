package io.github.jiwoobum.harupin;

import android.app.Activity;
import android.os.Bundle;
import android.widget.ScrollView;
import android.widget.TextView;

/** 헬스 커넥트가 권한을 물을 때 띄우는 하루핀 개인정보 안내. */
public class PrivacyActivity extends Activity {
    @Override
    protected void onCreate(Bundle b) {
        super.onCreate(b);
        ScrollView sv = new ScrollView(this);
        sv.setFitsSystemWindows(true);
        TextView tv = new TextView(this);
        int p = (int) (20 * getResources().getDisplayMetrics().density);
        tv.setPadding(p, p, p, p);
        tv.setTextSize(16);
        tv.setLineSpacing(0, 1.35f);
        tv.setText("하루핀 개인정보 안내\n\n"
                + "• 걸음 수와 걸은 거리: 헬스 커넥트(삼성 헬스 등)에서 읽어 와 하루핀 화면에 보여 주는 데만 써요.\n\n"
                + "• 다닌 길: 발자국 기록을 켜면 위치와 걷기·차 타기 정보를 이 휴대폰 안에만 저장해요. 하루핀이 따로 모으거나 다른 곳으로 보내지 않아요.\n\n"
                + "• 언제든 하루핀 설정에서 기록을 끄고 지울 수 있어요.\n\n"
                + "• 구글 시트 수첩을 연결했다면 직접 적은 기록과 출퇴근 기록만 내 수첩으로 보내요.");
        sv.addView(tv);
        setContentView(sv);
    }
}

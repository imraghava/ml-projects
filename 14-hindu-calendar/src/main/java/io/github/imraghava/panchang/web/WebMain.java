package io.github.imraghava.panchang.web;

import io.github.imraghava.panchang.Api;
import org.teavm.jso.JSBody;
import org.teavm.jso.JSFunctor;
import org.teavm.jso.JSObject;

/**
 * Entry point when TeaVM compiles this project to JavaScript: it hands the web page one function,
 * window.panchangDay(year, month, day, localMidnightMs, latitude, longitude), which returns JSON text.
 */
public final class WebMain {
    private WebMain() {
    }

    @JSFunctor
    public interface DayFunction extends JSObject {
        String day(int year, int month, int day, double midnightMs, double lat, double lon);
    }

    @JSBody(params = {"f"}, script = "window.panchangDay = f; window.dispatchEvent(new Event('panchang-ready'));")
    private static native void publish(DayFunction f);

    public static void main(String[] args) {
        publish((y, m, d, midnightMs, lat, lon) -> Api.day(y, m, d, midnightMs, lat, lon));
    }
}

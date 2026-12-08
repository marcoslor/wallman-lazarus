package com.breel.wallpapers19.location;

import android.os.Handler;
import android.os.Looper;

import org.json.JSONArray;
import org.json.JSONObject;

import java.io.ByteArrayOutputStream;
import java.io.InputStream;
import java.lang.ref.WeakReference;
import java.net.HttpURLConnection;
import java.net.URL;
import java.net.URLEncoder;
import java.nio.charset.StandardCharsets;
import java.util.ArrayList;
import java.util.List;
import java.util.Locale;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;

/**
 * Added by wallman port-apks (PORTING_SPEC.md §A5.18). Replaces P4's Google Places
 * autocomplete (which cannot authorise for the re-signed package) with Open-Meteo
 * Geocoding, which needs no key.
 *
 * Threading: {@link #query} runs on the main thread. After a debounce it hands the
 * request to one background thread, and posts the parsed results back to the main
 * thread. A newer query bumps the generation, so a stale response is dropped. Any
 * failure (no network, timeout, non-200, oversized or malformed body) yields an
 * empty list. Nothing here logs: never the query text, never coordinates.
 *
 * Lives in P4's package so it can reach the package-private picker adapter directly.
 * Build: see scripts/port-apks/README.md ("WallmanPlaceSearch").
 */
public final class WallmanPlaceSearch {
    static final String ENDPOINT = "https://geocoding-api.open-meteo.com/v1/search";
    static final int MIN_QUERY_LENGTH = 2;
    static final long DEBOUNCE_MS = 350L;
    static final int CONNECT_TIMEOUT_MS = 8000;
    static final int READ_TIMEOUT_MS = 8000;
    static final int MAX_BODY_BYTES = 256 * 1024;
    static final int MAX_RESULTS = 10;

    private static final Handler MAIN = new Handler(Looper.getMainLooper());
    private static ExecutorService sWorker; // main thread only
    private static Pending sPending; // main thread only
    private static volatile int sGeneration; // written on the main thread only

    private WallmanPlaceSearch() {}

    /** Main thread: the picker's search text changed. */
    public static void query(PlacePickerActivity activity, String text) {
        int generation = sGeneration + 1;
        sGeneration = generation;
        if (sPending != null) {
            MAIN.removeCallbacks(sPending);
            sPending = null;
        }
        String q = text == null ? "" : text.trim();
        if (q.length() < MIN_QUERY_LENGTH) {
            show(activity, new ArrayList<WallmanPlace>());
            return;
        }
        sPending = new Pending(generation, q, new WeakReference<PlacePickerActivity>(activity));
        MAIN.postDelayed(sPending, DEBOUNCE_MS);
    }

    static void show(PlacePickerActivity activity, List<WallmanPlace> places) {
        if (activity == null || activity.isFinishing() || activity.isDestroyed()) {
            return;
        }
        PlacePickerActivity.PlaceAdapter adapter = PlacePickerActivity.access$100(activity);
        if (adapter != null) {
            adapter.setData(places);
        }
    }

    static String language() {
        String lang = Locale.getDefault().getLanguage();
        return lang == null || lang.isEmpty() ? "en" : lang;
    }

    static String buildUrl(String query, String language) throws Exception {
        return ENDPOINT
                + "?name=" + URLEncoder.encode(query, "UTF-8")
                + "&count=" + MAX_RESULTS
                + "&language=" + URLEncoder.encode(language, "UTF-8")
                + "&format=json";
    }

    /** Background thread. Never throws; an empty list on any failure. */
    static List<WallmanPlace> search(String query, String language) {
        HttpURLConnection connection = null;
        try {
            connection = (HttpURLConnection) new URL(buildUrl(query, language)).openConnection();
            connection.setConnectTimeout(CONNECT_TIMEOUT_MS);
            connection.setReadTimeout(READ_TIMEOUT_MS);
            connection.setUseCaches(false);
            connection.setRequestProperty("Accept", "application/json");
            if (connection.getResponseCode() != 200) {
                return new ArrayList<WallmanPlace>();
            }
            InputStream in = connection.getInputStream();
            byte[] body;
            try {
                body = readCapped(in, MAX_BODY_BYTES);
            } finally {
                in.close();
            }
            if (body == null) {
                return new ArrayList<WallmanPlace>();
            }
            return parse(new String(body, StandardCharsets.UTF_8));
        } catch (Exception e) {
            return new ArrayList<WallmanPlace>();
        } finally {
            if (connection != null) {
                connection.disconnect();
            }
        }
    }

    /** Reads at most `cap` bytes; null when the body is larger. */
    static byte[] readCapped(InputStream in, int cap) throws Exception {
        ByteArrayOutputStream out = new ByteArrayOutputStream();
        byte[] buffer = new byte[8192];
        int n;
        while ((n = in.read(buffer)) != -1) {
            if (out.size() + n > cap) {
                return null;
            }
            out.write(buffer, 0, n);
        }
        return out.toByteArray();
    }

    static List<WallmanPlace> parse(String json) throws Exception {
        ArrayList<WallmanPlace> places = new ArrayList<WallmanPlace>();
        JSONArray results = new JSONObject(json).optJSONArray("results");
        if (results == null) {
            return places;
        }
        for (int i = 0; i < results.length() && places.size() < MAX_RESULTS; i++) {
            JSONObject r = results.optJSONObject(i);
            if (r == null) {
                continue;
            }
            String name = text(r, "name");
            double lat = r.optDouble("latitude", Double.NaN);
            double lng = r.optDouble("longitude", Double.NaN);
            if (name.isEmpty() || !(lat >= -90.0 && lat <= 90.0) || !(lng >= -180.0 && lng <= 180.0)) {
                continue;
            }
            places.add(new WallmanPlace(name, subtitle(text(r, "admin1"), text(r, "country")), lat, lng));
        }
        return places;
    }

    static String text(JSONObject o, String key) {
        if (o.isNull(key)) {
            return "";
        }
        return o.optString(key, "").trim();
    }

    static String subtitle(String admin1, String country) {
        if (admin1.isEmpty()) {
            return country;
        }
        if (country.isEmpty() || admin1.equals(country)) {
            return admin1;
        }
        return admin1 + ", " + country;
    }

    static ExecutorService worker() {
        if (sWorker == null) {
            sWorker = Executors.newSingleThreadExecutor();
        }
        return sWorker;
    }

    /** Main thread, after the debounce. */
    static final class Pending implements Runnable {
        final int generation;
        final String query;
        final WeakReference<PlacePickerActivity> activity;

        Pending(int generation, String query, WeakReference<PlacePickerActivity> activity) {
            this.generation = generation;
            this.query = query;
            this.activity = activity;
        }

        @Override
        public void run() {
            if (sPending == this) {
                sPending = null;
            }
            if (generation != sGeneration) {
                return;
            }
            worker().execute(new Fetch(generation, query, language(), activity));
        }
    }

    /** Background thread. */
    static final class Fetch implements Runnable {
        final int generation;
        final String query;
        final String language;
        final WeakReference<PlacePickerActivity> activity;

        Fetch(int generation, String query, String language,
                WeakReference<PlacePickerActivity> activity) {
            this.generation = generation;
            this.query = query;
            this.language = language;
            this.activity = activity;
        }

        @Override
        public void run() {
            if (generation != sGeneration) {
                return; // superseded while queued: skip the request
            }
            List<WallmanPlace> places = search(query, language);
            MAIN.post(new Deliver(generation, places, activity));
        }
    }

    /** Main thread: drop the response unless it answers the newest query. */
    static final class Deliver implements Runnable {
        final int generation;
        final List<WallmanPlace> places;
        final WeakReference<PlacePickerActivity> activity;

        Deliver(int generation, List<WallmanPlace> places,
                WeakReference<PlacePickerActivity> activity) {
            this.generation = generation;
            this.places = places;
            this.activity = activity;
        }

        @Override
        public void run() {
            if (generation != sGeneration) {
                return;
            }
            show(activity.get(), places);
        }
    }
}

package com.breel.wallpapers19.location;

/**
 * Added by wallman port-apks (PORTING_SPEC.md §A5.18). One place-search result:
 * what P4's picker list shows (title + subtitle) and what selecting it stores.
 */
public final class WallmanPlace {
    public final String name;
    public final String subtitle;
    public final double latitude;
    public final double longitude;

    public WallmanPlace(String name, String subtitle, double latitude, double longitude) {
        this.name = name;
        this.subtitle = subtitle;
        this.latitude = latitude;
        this.longitude = longitude;
    }
}

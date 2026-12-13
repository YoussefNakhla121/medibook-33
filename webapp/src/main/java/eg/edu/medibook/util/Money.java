package eg.edu.medibook.util;

import com.google.gson.JsonObject;

import java.util.Locale;

/** Money is always shown with 2 decimals and the currency (spec section 7). */
public final class Money {

    private Money() {
    }

    public static String format(double amount) {
        return String.format(Locale.US, "%.2f EGP", amount);
    }

    /** Reads a money field from a service reply and formats it. */
    public static String format(JsonObject object, String field) {
        if (object == null || !object.has(field) || object.get(field).isJsonNull()) {
            return format(0.0);
        }
        return format(object.get(field).getAsDouble());
    }
}

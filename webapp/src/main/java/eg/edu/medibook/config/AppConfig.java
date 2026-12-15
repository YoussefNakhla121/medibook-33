package eg.edu.medibook.config;

import java.io.IOException;
import java.io.InputStream;
import java.util.Properties;

/**
 * Single place for every configurable value (ground rule 6).
 *
 * <p>The values are read from {@code config.properties} on the classpath, so
 * the same WAR runs against different hosts without a code change.</p>
 */
public final class AppConfig {

    private static final Properties PROPERTIES = new Properties();

    static {
        try (InputStream stream = AppConfig.class.getClassLoader()
                .getResourceAsStream("config.properties")) {
            if (stream == null) {
                throw new IllegalStateException("config.properties not found on the classpath");
            }
            PROPERTIES.load(stream);
        } catch (IOException e) {
            throw new IllegalStateException("could not read config.properties", e);
        }
    }

    private AppConfig() {
    }

    public static String get(String key, String fallback) {
        String value = PROPERTIES.getProperty(key);
        return (value == null || value.trim().isEmpty()) ? fallback : value.trim();
    }

    public static int getInt(String key, int fallback) {
        try {
            return Integer.parseInt(get(key, String.valueOf(fallback)));
        } catch (NumberFormatException e) {
            return fallback;
        }
    }

    /** Team parameters of spec section 3. */
    public static int teamNumber() {
        return getInt("team.number", 33);
    }

    public static String clinicName() {
        return get("clinic.name", "MediBook-" + teamNumber());
    }

    /** Loyalty threshold: 3 + (T mod 3) completed visits (spec section 3). */
    public static int loyaltyThreshold() {
        return 3 + (teamNumber() % 3);
    }

    public static String doctorServiceUrl() {
        return get("doctor.service.url", "http://localhost:5002");
    }

    public static String billingServiceUrl() {
        return get("billing.service.url", "http://localhost:5003");
    }

    public static String patientServiceUrl() {
        return get("patient.service.url", "http://localhost:5004");
    }

    public static String appointmentServiceUrl() {
        return get("appointment.service.url", "http://localhost:5001");
    }

    public static String notificationServiceUrl() {
        return get("notification.service.url", "http://localhost:5005");
    }

    /** Ground rule 5: requests to the services use timeout=3. */
    public static int requestTimeoutSeconds() {
        return getInt("request.timeout.seconds", 3);
    }
}

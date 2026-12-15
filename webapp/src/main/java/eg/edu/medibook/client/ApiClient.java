package eg.edu.medibook.client;

import com.google.gson.Gson;
import com.google.gson.JsonArray;
import com.google.gson.JsonElement;
import com.google.gson.JsonObject;
import com.google.gson.JsonParser;
import eg.edu.medibook.config.AppConfig;

import java.io.IOException;
import java.net.URI;
import java.net.http.HttpClient;
import java.net.http.HttpRequest;
import java.net.http.HttpResponse;
import java.time.Duration;

/**
 * The only place the JSP application talks to the Flask services.
 *
 * <p>Every call goes through {@link HttpClient} with a 3 second connect and
 * request timeout, and every reply is parsed as JSON with Gson. A 4xx or 5xx
 * becomes an {@link ApiException} carrying the service's own error code and
 * message; an unreachable service becomes a {@link ServiceDownException}.</p>
 */
public final class ApiClient {

    private static final Gson GSON = new Gson();

    private static final HttpClient CLIENT = HttpClient.newBuilder()
            .connectTimeout(Duration.ofSeconds(AppConfig.requestTimeoutSeconds()))
            .build();

    private ApiClient() {
    }

    public static JsonArray getArray(String baseUrl, String path)
            throws ApiException, ServiceDownException {
        JsonElement element = send(baseUrl + path, "GET", null);
        if (!element.isJsonArray()) {
            throw new ServiceDownException("Expected a JSON array from " + path, null);
        }
        return element.getAsJsonArray();
    }

    public static JsonObject getObject(String baseUrl, String path)
            throws ApiException, ServiceDownException {
        JsonElement element = send(baseUrl + path, "GET", null);
        if (!element.isJsonObject()) {
            throw new ServiceDownException("Expected a JSON object from " + path, null);
        }
        return element.getAsJsonObject();
    }

    public static JsonObject postObject(String baseUrl, String path, JsonObject body)
            throws ApiException, ServiceDownException {
        JsonElement element = send(baseUrl + path, "POST", body);
        if (!element.isJsonObject()) {
            throw new ServiceDownException("Expected a JSON object from " + path, null);
        }
        return element.getAsJsonObject();
    }

    /** PUT with a JSON body: cancel, complete and reschedule (phase 3). */
    public static JsonObject putObject(String baseUrl, String path, JsonObject body)
            throws ApiException, ServiceDownException {
        JsonElement element = send(baseUrl + path, "PUT", body);
        if (!element.isJsonObject()) {
            throw new ServiceDownException("Expected a JSON object from " + path, null);
        }
        return element.getAsJsonObject();
    }

    private static JsonElement send(String url, String method, JsonObject body)
            throws ApiException, ServiceDownException {

        HttpRequest.Builder builder = HttpRequest.newBuilder(URI.create(url))
                .timeout(Duration.ofSeconds(AppConfig.requestTimeoutSeconds()))
                .header("Accept", "application/json");

        if ("GET".equals(method)) {
            builder.GET();
        } else {
            String payload = (body == null ? "{}" : GSON.toJson(body));
            builder.header("Content-Type", "application/json");
            builder.method(method, HttpRequest.BodyPublishers.ofString(payload));
        }

        HttpResponse<String> response;
        try {
            response = CLIENT.send(builder.build(), HttpResponse.BodyHandlers.ofString());
        } catch (IOException e) {
            throw new ServiceDownException("Could not reach " + url, e);
        } catch (InterruptedException e) {
            Thread.currentThread().interrupt();
            throw new ServiceDownException("Interrupted while calling " + url, e);
        }

        String text = response.body() == null ? "" : response.body();
        JsonElement element;
        try {
            element = JsonParser.parseString(text);
        } catch (RuntimeException e) {
            throw new ServiceDownException("Reply from " + url + " was not JSON", e);
        }

        int status = response.statusCode();
        if (status >= 400) {
            throw new ApiException(status, errorCode(element), errorMessage(element, status));
        }
        return element;
    }

    private static String errorCode(JsonElement element) {
        if (element.isJsonObject()) {
            JsonObject error = element.getAsJsonObject().getAsJsonObject("error");
            if (error != null && error.has("code")) {
                return error.get("code").getAsString();
            }
        }
        return "UNKNOWN_ERROR";
    }

    private static String errorMessage(JsonElement element, int status) {
        if (element.isJsonObject()) {
            JsonObject error = element.getAsJsonObject().getAsJsonObject("error");
            if (error != null && error.has("message")) {
                return error.get("message").getAsString();
            }
        }
        return "Request failed with HTTP " + status;
    }
}

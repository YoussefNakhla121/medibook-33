package eg.edu.medibook.client;

/**
 * A service answered with a 4xx or 5xx status and the shared error body
 * {@code {"error": {"code": ..., "message": ...}}} (ground rule 3).
 */
public class ApiException extends Exception {

    private final int status;
    private final String code;

    public ApiException(int status, String code, String message) {
        super(message);
        this.status = status;
        this.code = code;
    }

    public int getStatus() {
        return status;
    }

    public String getCode() {
        return code;
    }
}

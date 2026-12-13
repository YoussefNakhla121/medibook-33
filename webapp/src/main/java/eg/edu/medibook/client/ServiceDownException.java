package eg.edu.medibook.client;

/**
 * The service could not be reached at all: connection refused, timeout, or a
 * reply that was not JSON (ground rule 5).
 */
public class ServiceDownException extends Exception {

    public ServiceDownException(String message, Throwable cause) {
        super(message, cause);
    }
}

package eg.edu.medibook.servlet;

import eg.edu.medibook.client.ApiException;
import eg.edu.medibook.client.ServiceDownException;

import jakarta.servlet.ServletException;
import jakarta.servlet.http.HttpServlet;
import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpServletResponse;
import jakarta.servlet.http.HttpSession;

import java.io.IOException;

/**
 * Shared plumbing: the logged-in patient, and the two ways a call to a Flask
 * service can fail.
 *
 * <p>A 4xx/5xx goes to error.jsp with the service's own message; a service that
 * cannot be reached shows the "temporarily unavailable" message. No Java stack
 * trace ever reaches the browser (spec section 7).</p>
 */
public abstract class BaseServlet extends HttpServlet {

    public static final String SESSION_PATIENT_ID = "patient_id";
    public static final String SESSION_PATIENT_NAME = "patient_name";

    protected Integer sessionPatientId(HttpServletRequest request) {
        HttpSession session = request.getSession(false);
        if (session == null) {
            return null;
        }
        Object value = session.getAttribute(SESSION_PATIENT_ID);
        return value instanceof Integer ? (Integer) value : null;
    }

    protected void showError(HttpServletRequest request, HttpServletResponse response,
                             String code, String message)
            throws ServletException, IOException {
        request.setAttribute("errorCode", code);
        request.setAttribute("errorMessage", message);
        request.getRequestDispatcher("/error.jsp").forward(request, response);
    }

    protected void showApiError(HttpServletRequest request, HttpServletResponse response,
                                ApiException failure)
            throws ServletException, IOException {
        showError(request, response, failure.getCode(), failure.getMessage());
    }

    protected void showServiceDown(HttpServletRequest request, HttpServletResponse response)
            throws ServletException, IOException {
        showError(request, response, "SERVICE_UNAVAILABLE",
                "This service is temporarily unavailable, please try again");
    }

    protected void showServiceDown(HttpServletRequest request, HttpServletResponse response,
                                   ServiceDownException failure)
            throws ServletException, IOException {
        log("service unavailable: " + failure.getMessage(), failure);
        showServiceDown(request, response);
    }
}

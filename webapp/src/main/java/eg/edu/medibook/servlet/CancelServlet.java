package eg.edu.medibook.servlet;

import com.google.gson.JsonObject;
import eg.edu.medibook.client.ApiClient;
import eg.edu.medibook.client.ApiException;
import eg.edu.medibook.client.ServiceDownException;
import eg.edu.medibook.config.AppConfig;

import jakarta.servlet.ServletException;
import jakarta.servlet.annotation.WebServlet;
import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpServletResponse;

import java.io.IOException;

/**
 * The Cancel button on my-appointments.jsp: Appointment
 * PUT /api/appointments/{id}/cancel (spec section 6.2).
 *
 * <p>The page is reloaded afterwards, so a refresh cannot cancel twice; a
 * service error goes to error.jsp with the service's own message.</p>
 */
@WebServlet("/cancel")
public class CancelServlet extends BaseServlet {

    @Override
    protected void doPost(HttpServletRequest request, HttpServletResponse response)
            throws ServletException, IOException {

        if (sessionPatientId(request) == null) {
            response.sendRedirect(request.getContextPath() + "/login.jsp");
            return;
        }

        String appointmentId = request.getParameter("appointment_id");
        if (appointmentId == null || !appointmentId.matches("\\d+")) {
            showError(request, response, "VALIDATION_ERROR", "Please pick an appointment first");
            return;
        }

        try {
            JsonObject cancelled = ApiClient.putObject(
                    AppConfig.appointmentServiceUrl(),
                    "/api/appointments/" + appointmentId + "/cancel",
                    new JsonObject());
            String notification = cancelled.has("notification")
                    ? cancelled.get("notification").getAsString() : "";
            response.sendRedirect(request.getContextPath()
                    + "/my-appointments?cancelled=" + appointmentId
                    + "&notification=" + ("SENT".equals(notification) ? "sent" : "failed"));
        } catch (ApiException failure) {
            showApiError(request, response, failure);
        } catch (ServiceDownException failure) {
            showServiceDown(request, response, failure);
        }
    }
}

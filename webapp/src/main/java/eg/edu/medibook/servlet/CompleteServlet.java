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
import java.net.URLEncoder;
import java.nio.charset.StandardCharsets;

/**
 * The "Mark completed" button on doctor.jsp (F1): Appointment
 * PUT /api/appointments/{id}/complete (spec section 6.3), which also counts
 * the visit towards the patient's loyalty discount.
 */
@WebServlet("/complete")
public class CompleteServlet extends BaseServlet {

    @Override
    protected void doPost(HttpServletRequest request, HttpServletResponse response)
            throws ServletException, IOException {

        if (sessionPatientId(request) == null) {
            response.sendRedirect(request.getContextPath() + "/login.jsp");
            return;
        }

        String appointmentId = request.getParameter("appointment_id");
        String doctorId = request.getParameter("doctor_id");
        String date = request.getParameter("date");
        if (appointmentId == null || !appointmentId.matches("\\d+")) {
            showError(request, response, "VALIDATION_ERROR", "Please pick an appointment first");
            return;
        }

        try {
            JsonObject completed = ApiClient.putObject(
                    AppConfig.appointmentServiceUrl(),
                    "/api/appointments/" + appointmentId + "/complete",
                    new JsonObject());
            String notification = completed.has("notification")
                    ? completed.get("notification").getAsString() : "";

            StringBuilder back = new StringBuilder(request.getContextPath() + "/doctor?completed=")
                    .append(appointmentId)
                    .append("&notification=").append("SENT".equals(notification) ? "sent" : "failed");
            if (doctorId != null && doctorId.matches("\\d+")) {
                back.append("&doctor_id=").append(doctorId);
            }
            if (date != null && date.matches("\\d{4}-\\d{2}-\\d{2}")) {
                back.append("&date=").append(URLEncoder.encode(date, StandardCharsets.UTF_8));
            }
            response.sendRedirect(back.toString());
        } catch (ApiException failure) {
            showApiError(request, response, failure);
        } catch (ServiceDownException failure) {
            showServiceDown(request, response, failure);
        }
    }
}

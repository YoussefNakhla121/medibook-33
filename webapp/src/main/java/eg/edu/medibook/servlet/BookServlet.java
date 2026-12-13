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
 * confirmation.jsp: books the appointment through Appointment
 * POST /api/appointments/book and shows the confirmation.
 */
@WebServlet("/confirm")
public class BookServlet extends BaseServlet {

    @Override
    protected void doPost(HttpServletRequest request, HttpServletResponse response)
            throws ServletException, IOException {

        Integer patientId = sessionPatientId(request);
        if (patientId == null) {
            response.sendRedirect(request.getContextPath() + "/login.jsp");
            return;
        }

        String doctorId = request.getParameter("doctor_id");
        String slotId = request.getParameter("slot_id");
        String reason = request.getParameter("reason");

        if (doctorId == null || !doctorId.matches("\\d+")
                || slotId == null || !slotId.matches("\\d+")) {
            showError(request, response, "VALIDATION_ERROR", "Please pick a doctor and a slot first");
            return;
        }

        JsonObject body = new JsonObject();
        body.addProperty("patient_id", patientId);
        body.addProperty("doctor_id", Integer.parseInt(doctorId));
        body.addProperty("slot_id", Integer.parseInt(slotId));
        body.addProperty("reason", reason == null ? "" : reason.trim());

        try {
            JsonObject booking = ApiClient.postObject(
                    AppConfig.appointmentServiceUrl(), "/api/appointments/book", body);
            request.setAttribute("booking", booking);
            request.getRequestDispatcher("/confirmation.jsp").forward(request, response);
        } catch (ApiException failure) {
            showApiError(request, response, failure);
        } catch (ServiceDownException failure) {
            showServiceDown(request, response, failure);
        }
    }
}

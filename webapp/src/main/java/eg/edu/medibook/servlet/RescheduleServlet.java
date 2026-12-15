package eg.edu.medibook.servlet;

import com.google.gson.JsonArray;
import com.google.gson.JsonElement;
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
import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

/**
 * reschedule.jsp (F2, bonus): pick another free slot of the same doctor.
 *
 * <p>GET shows the appointment with the doctor's free slots; POST calls
 * Appointment PUT /api/appointments/{id}/reschedule, which reserves the new
 * slot, releases the old one and notifies the patient.</p>
 */
@WebServlet("/reschedule")
public class RescheduleServlet extends BaseServlet {

    @Override
    protected void doGet(HttpServletRequest request, HttpServletResponse response)
            throws ServletException, IOException {

        Integer patientId = sessionPatientId(request);
        if (patientId == null) {
            response.sendRedirect(request.getContextPath() + "/login.jsp");
            return;
        }

        String appointmentId = request.getParameter("appointment_id");
        if (appointmentId == null || !appointmentId.matches("\\d+")) {
            showError(request, response, "VALIDATION_ERROR", "Please pick an appointment first");
            return;
        }

        try {
            JsonObject appointment = ApiClient.getObject(
                    AppConfig.appointmentServiceUrl(), "/api/appointments/" + appointmentId);

            if (!"CONFIRMED".equals(appointment.get("status").getAsString())) {
                showError(request, response, "INVALID_STATUS",
                        "Appointment " + appointmentId + " is "
                                + appointment.get("status").getAsString()
                                + "; only a CONFIRMED appointment can be rescheduled");
                return;
            }

            String doctorId = appointment.get("doctor_id").getAsString();
            JsonObject doctor = ApiClient.getObject(
                    AppConfig.doctorServiceUrl(), "/api/doctors/" + doctorId);
            JsonArray slots = ApiClient.getArray(
                    AppConfig.doctorServiceUrl(), "/api/doctors/" + doctorId + "/slots");

            Map<String, List<JsonObject>> byDate = new LinkedHashMap<>();
            String currentSlot = appointment.get("slot_id").getAsString();
            for (JsonElement element : slots) {
                JsonObject slot = element.getAsJsonObject();
                if (currentSlot.equals(slot.get("slot_id").getAsString())) {
                    continue;
                }
                byDate.computeIfAbsent(slot.get("slot_date").getAsString(), key -> new ArrayList<>())
                        .add(slot);
            }

            request.setAttribute("appointment", appointment);
            request.setAttribute("doctor", doctor);
            request.setAttribute("slotsByDate", byDate);
            request.getRequestDispatcher("/reschedule.jsp").forward(request, response);
        } catch (ApiException failure) {
            showApiError(request, response, failure);
        } catch (ServiceDownException failure) {
            showServiceDown(request, response, failure);
        }
    }

    @Override
    protected void doPost(HttpServletRequest request, HttpServletResponse response)
            throws ServletException, IOException {

        if (sessionPatientId(request) == null) {
            response.sendRedirect(request.getContextPath() + "/login.jsp");
            return;
        }

        String appointmentId = request.getParameter("appointment_id");
        String newSlotId = request.getParameter("new_slot_id");
        if (appointmentId == null || !appointmentId.matches("\\d+")) {
            showError(request, response, "VALIDATION_ERROR", "Please pick an appointment first");
            return;
        }
        if (newSlotId == null || !newSlotId.matches("\\d+")) {
            showError(request, response, "VALIDATION_ERROR", "Please pick a new slot first");
            return;
        }

        JsonObject body = new JsonObject();
        body.addProperty("new_slot_id", Integer.parseInt(newSlotId));

        try {
            ApiClient.putObject(
                    AppConfig.appointmentServiceUrl(),
                    "/api/appointments/" + appointmentId + "/reschedule",
                    body);
            response.sendRedirect(request.getContextPath()
                    + "/my-appointments?rescheduled=" + appointmentId);
        } catch (ApiException failure) {
            showApiError(request, response, failure);
        } catch (ServiceDownException failure) {
            showServiceDown(request, response, failure);
        }
    }
}

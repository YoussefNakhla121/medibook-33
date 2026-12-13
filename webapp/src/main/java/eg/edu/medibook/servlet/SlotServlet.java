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

/** slots.jsp: the available slots of one doctor, grouped by date. */
@WebServlet("/slots")
public class SlotServlet extends BaseServlet {

    @Override
    protected void doGet(HttpServletRequest request, HttpServletResponse response)
            throws ServletException, IOException {

        String doctorId = request.getParameter("doctor_id");
        if (doctorId == null || !doctorId.matches("\\d+")) {
            showError(request, response, "VALIDATION_ERROR", "Please pick a doctor first");
            return;
        }

        try {
            JsonObject doctor = ApiClient.getObject(
                    AppConfig.doctorServiceUrl(), "/api/doctors/" + doctorId);
            JsonArray slots = ApiClient.getArray(
                    AppConfig.doctorServiceUrl(), "/api/doctors/" + doctorId + "/slots");

            Map<String, List<JsonObject>> byDate = new LinkedHashMap<>();
            for (JsonElement element : slots) {
                JsonObject slot = element.getAsJsonObject();
                String date = slot.get("slot_date").getAsString();
                byDate.computeIfAbsent(date, key -> new ArrayList<>()).add(slot);
            }

            request.setAttribute("doctor", doctor);
            request.setAttribute("slotsByDate", byDate);
            request.getRequestDispatcher("/slots.jsp").forward(request, response);
        } catch (ApiException failure) {
            showApiError(request, response, failure);
        } catch (ServiceDownException failure) {
            showServiceDown(request, response, failure);
        }
    }
}

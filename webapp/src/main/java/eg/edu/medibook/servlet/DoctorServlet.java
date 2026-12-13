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
import java.net.URLEncoder;
import java.nio.charset.StandardCharsets;
import java.util.TreeSet;

/** index.jsp: doctors, with an optional specialty filter. */
@WebServlet("/doctors")
public class DoctorServlet extends BaseServlet {

    @Override
    protected void doGet(HttpServletRequest request, HttpServletResponse response)
            throws ServletException, IOException {

        String specialty = request.getParameter("specialty");
        if (specialty != null) {
            specialty = specialty.trim();
        }

        try {
            JsonArray allDoctors = ApiClient.getArray(
                    AppConfig.doctorServiceUrl(), "/api/doctors");

            JsonArray doctors = allDoctors;
            if (specialty != null && !specialty.isEmpty()) {
                String encoded = URLEncoder.encode(specialty, StandardCharsets.UTF_8);
                doctors = ApiClient.getArray(
                        AppConfig.doctorServiceUrl(), "/api/doctors?specialty=" + encoded);
            }

            TreeSet<String> specialties = new TreeSet<>();
            for (JsonElement element : allDoctors) {
                JsonObject doctor = element.getAsJsonObject();
                if (doctor.has("specialty")) {
                    specialties.add(doctor.get("specialty").getAsString());
                }
            }

            request.setAttribute("doctors", doctors);
            request.setAttribute("specialties", specialties);
            request.setAttribute("selectedSpecialty", specialty == null ? "" : specialty);
            request.getRequestDispatcher("/index.jsp").forward(request, response);
        } catch (ApiException failure) {
            showApiError(request, response, failure);
        } catch (ServiceDownException failure) {
            showServiceDown(request, response, failure);
        }
    }
}

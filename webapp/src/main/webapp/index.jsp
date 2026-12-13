<%@ page contentType="text/html; charset=UTF-8" pageEncoding="UTF-8" %>
<%@ page import="com.google.gson.JsonArray" %>
<%@ page import="com.google.gson.JsonElement" %>
<%@ page import="com.google.gson.JsonObject" %>
<%@ page import="eg.edu.medibook.util.Money" %>
<%@ page import="java.util.TreeSet" %>
<%
    String pageTitle = "Doctors";
%>
<%@ include file="/WEB-INF/jspf/header.jspf" %>
<%
    if (session.getAttribute("patient_id") == null) {
        response.sendRedirect(contextPath + "/login.jsp");
        return;
    }
    JsonArray doctors = (JsonArray) request.getAttribute("doctors");
    if (doctors == null) {
        // Opened directly rather than through DoctorServlet: go and load it.
        response.sendRedirect(contextPath + "/doctors");
        return;
    }
    TreeSet<String> specialties = (TreeSet<String>) request.getAttribute("specialties");
    String selected = (String) request.getAttribute("selectedSpecialty");
    if (selected == null) {
        selected = "";
    }
%>
<h1>Our doctors</h1>

<div class="card">
    <form method="get" action="<%= contextPath %>/doctors">
        <label for="specialty">Filter by specialty</label>
        <select id="specialty" name="specialty" onchange="this.form.submit()">
            <option value="">All specialties</option>
            <% if (specialties != null) {
                   for (String specialty : specialties) { %>
                <option value="<%= Html.escape(specialty) %>" <%= specialty.equals(selected) ? "selected" : "" %>><%= Html.escape(specialty) %></option>
            <%     }
               } %>
        </select>
        <noscript><p><button class="btn small" type="submit">Filter</button></p></noscript>
    </form>
</div>

<div class="card">
    <% if (doctors.size() == 0) { %>
        <p class="muted">No doctors match that specialty.</p>
    <% } else { %>
    <table>
        <thead>
        <tr>
            <th>Doctor</th>
            <th>Specialty</th>
            <th>Room</th>
            <th class="num">Consultation</th>
            <th></th>
        </tr>
        </thead>
        <tbody>
        <% for (JsonElement element : doctors) {
               JsonObject doctor = element.getAsJsonObject();
               String doctorId = doctor.get("doctor_id").getAsString(); %>
        <tr>
            <td><strong><%= Html.escape(doctor.get("name").getAsString()) %></strong></td>
            <td><%= Html.escape(doctor.get("specialty").getAsString()) %></td>
            <td><%= Html.escape(doctor.get("room").getAsString()) %></td>
            <td class="num"><%= Money.format(doctor, "consultation_fee") %></td>
            <td><a class="btn small" href="<%= contextPath %>/slots?doctor_id=<%= doctorId %>">Free slots</a></td>
        </tr>
        <% } %>
        </tbody>
    </table>
    <% } %>
</div>
<%@ include file="/WEB-INF/jspf/footer.jspf" %>

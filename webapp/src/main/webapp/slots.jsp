<%@ page contentType="text/html; charset=UTF-8" pageEncoding="UTF-8" %>
<%@ page import="com.google.gson.JsonObject" %>
<%@ page import="eg.edu.medibook.util.Money" %>
<%@ page import="java.util.List" %>
<%@ page import="java.util.Map" %>
<%
    String pageTitle = "Free slots";
%>
<%@ include file="/WEB-INF/jspf/header.jspf" %>
<%
    JsonObject doctor = (JsonObject) request.getAttribute("doctor");
    Map<String, List<JsonObject>> slotsByDate = (Map<String, List<JsonObject>>) request.getAttribute("slotsByDate");
    if (doctor == null) {
        response.sendRedirect(contextPath + "/doctors");
        return;
    }
    String doctorId = doctor.get("doctor_id").getAsString();
%>
<p><a class="muted" href="<%= contextPath %>/doctors">&larr; All doctors</a></p>
<h1><%= Html.escape(doctor.get("name").getAsString()) %></h1>
<p class="muted">
    <%= Html.escape(doctor.get("specialty").getAsString()) %>
    &middot; room <%= Html.escape(doctor.get("room").getAsString()) %>
    &middot; consultation <%= Money.format(doctor, "consultation_fee") %>
</p>

<div class="card">
    <h2 style="margin-top:0">Available slots</h2>
    <% if (slotsByDate == null || slotsByDate.isEmpty()) { %>
        <p class="muted">This doctor has no free slots right now.</p>
    <% } else {
           for (Map.Entry<String, List<JsonObject>> entry : slotsByDate.entrySet()) { %>
        <h2><%= Html.escape(entry.getKey()) %></h2>
        <div class="slot-list">
            <% for (JsonObject slot : entry.getValue()) { %>
            <a class="slot" href="<%= contextPath %>/book?doctor_id=<%= doctorId %>&amp;slot_id=<%= slot.get("slot_id").getAsString() %>"><%= Html.escape(slot.get("start_time").getAsString()) %></a>
            <% } %>
        </div>
    <%     }
       } %>
</div>
<%@ include file="/WEB-INF/jspf/footer.jspf" %>

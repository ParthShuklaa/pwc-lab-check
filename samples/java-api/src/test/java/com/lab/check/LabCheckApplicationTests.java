package com.lab.check;

import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.*;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.*;

import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.autoconfigure.web.servlet.AutoConfigureMockMvc;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.http.MediaType;
import org.springframework.test.web.servlet.MockMvc;

@SpringBootTest
@AutoConfigureMockMvc
class LabCheckApplicationTests {

    @Autowired MockMvc mvc;

    @Test
    void health() throws Exception {
        mvc.perform(get("/health")).andExpect(status().isOk()).andExpect(jsonPath("$.status").value("ok"));
    }

    @Test
    void createClaim() throws Exception {
        mvc.perform(post("/claims").contentType(MediaType.APPLICATION_JSON)
                .content("{\"title\":\"Taxi\",\"amountInr\":450}"))
            .andExpect(status().isCreated());
    }

    @Test
    void policyLimitRejected() throws Exception {
        mvc.perform(post("/claims").contentType(MediaType.APPLICATION_JSON)
                .content("{\"title\":\"Laptop\",\"amountInr\":90000}"))
            .andExpect(status().isBadRequest());
    }
}

package com.lab.check;

import jakarta.validation.Valid;
import jakarta.validation.constraints.DecimalMax;
import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.Positive;
import java.util.Map;
import java.util.concurrent.atomic.AtomicLong;
import org.springframework.boot.SpringApplication;
import org.springframework.boot.autoconfigure.SpringBootApplication;
import org.springframework.http.HttpStatus;
import org.springframework.web.bind.annotation.*;

@SpringBootApplication
@RestController
public class LabCheckApplication {

    record Claim(@NotBlank String title, @Positive @DecimalMax("50000") double amountInr) {}

    private final AtomicLong ids = new AtomicLong();

    public static void main(String[] args) {
        SpringApplication.run(LabCheckApplication.class, args);
    }

    @GetMapping("/health")
    Map<String, String> health() {
        return Map.of("status", "ok");
    }

    @PostMapping("/claims")
    @ResponseStatus(HttpStatus.CREATED)
    Map<String, Object> create(@Valid @RequestBody Claim claim) {
        return Map.of("id", ids.incrementAndGet(), "title", claim.title());
    }
}

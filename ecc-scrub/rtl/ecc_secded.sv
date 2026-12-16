module ecc_secded_encode (
    input  logic [31:0] data_i,
    output logic [38:0] code_o
);
    integer position;
    integer data_bit;
    integer check;
    logic parity_value;
    always_comb begin
        code_o = '0;
        data_bit = 0;
        for (position = 1; position <= 38; position = position + 1) begin
            if ((position != 1) && (position != 2) && (position != 4) &&
                (position != 8) && (position != 16) && (position != 32)) begin
                code_o[position-1] = data_i[data_bit];
                data_bit = data_bit + 1;
            end
        end
        for (check = 1; check <= 32; check = check << 1) begin
            parity_value = 1'b0;
            for (position = 1; position <= 38; position = position + 1)
                if ((position & check) != 0) parity_value = parity_value ^ code_o[position-1];
            code_o[check-1] = parity_value;
        end
        code_o[38] = ^code_o[37:0];
    end
endmodule

module ecc_secded_decode (
    input  logic [38:0] code_i,
    output logic [31:0] data_o,
    output logic [38:0] corrected_o,
    output logic [5:0] syndrome_o,
    output logic corrected_error_o,
    output logic double_error_o,
    output logic data_valid_o,
    output logic scrub_write_o
);
    integer position;
    integer data_bit;
    logic overall_mismatch;
    always_comb begin
        syndrome_o = '0;
        for (position = 1; position <= 38; position = position + 1)
            if (code_i[position-1]) syndrome_o = syndrome_o ^ position[5:0];
        overall_mismatch = ^code_i;
        corrected_o = code_i;
        corrected_error_o = 1'b0;
        double_error_o = 1'b0;
        data_valid_o = 1'b1;
        scrub_write_o = 1'b0;
        if ((syndrome_o != 0) && overall_mismatch) begin
            if (syndrome_o <= 38) begin
                corrected_o[syndrome_o-1] = ~corrected_o[syndrome_o-1];
                corrected_error_o = 1'b1;
                scrub_write_o = 1'b1;
            end else begin
                data_valid_o = 1'b0;
            end
        end else if ((syndrome_o == 0) && overall_mismatch) begin
            corrected_o[38] = ~corrected_o[38];
            corrected_error_o = 1'b1;
            scrub_write_o = 1'b1;
        end else if ((syndrome_o != 0) && !overall_mismatch) begin
            double_error_o = 1'b1;
            data_valid_o = 1'b0;
        end
        data_o = '0;
        data_bit = 0;
        for (position = 1; position <= 38; position = position + 1) begin
            if ((position != 1) && (position != 2) && (position != 4) &&
                (position != 8) && (position != 16) && (position != 32)) begin
                data_o[data_bit] = corrected_o[position-1];
                data_bit = data_bit + 1;
            end
        end
    end
endmodule


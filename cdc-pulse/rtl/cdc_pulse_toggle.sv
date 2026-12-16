module cdc_pulse_toggle (
    input  logic src_clk,
    input  logic src_rst_n,
    input  logic src_pulse,
    input  logic dst_clk,
    input  logic dst_rst_n,
    output logic dst_pulse
);
    logic src_toggle;
    (* ASYNC_REG = "TRUE" *) logic sync_meta;
    (* ASYNC_REG = "TRUE" *) logic sync_value;
    logic sync_value_d;

    always_ff @(posedge src_clk or negedge src_rst_n) begin
        if (!src_rst_n)
            src_toggle <= 1'b0;
        else if (src_pulse)
            src_toggle <= ~src_toggle;
    end

    always_ff @(posedge dst_clk or negedge dst_rst_n) begin
        if (!dst_rst_n) begin
            sync_meta   <= 1'b0;
            sync_value  <= 1'b0;
            sync_value_d <= 1'b0;
            dst_pulse   <= 1'b0;
        end else begin
            sync_meta    <= src_toggle;
            sync_value   <= sync_meta;
            sync_value_d <= sync_value;
            dst_pulse    <= sync_value ^ sync_value_d;
        end
    end
endmodule

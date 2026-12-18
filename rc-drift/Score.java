import java.nio.file.Files;
import java.nio.file.Path;
import java.util.Arrays;

class Score {
    static double[] parse(String line, int size) {
        double[] values = Arrays.stream(line.split(",", -1))
                .mapToDouble(Double::parseDouble).toArray();
        if (values.length != size || !Arrays.stream(values).allMatch(Double::isFinite))
            throw new IllegalArgumentException("Invalid feature count or non-finite input");
        return values;
    }

    public static void main(String[] args) throws Exception {
        if (args.length != 2) throw new IllegalArgumentException("Expected model.csv inputs.csv");
        var model = Files.readAllLines(Path.of(args[0]));
        try (var reader = Files.newBufferedReader(Path.of(args[1]))) {
            String header = reader.readLine();
            if (header == null || model.size() != 2 || !model.get(0).equals("bias," + header))
                throw new IllegalArgumentException("Feature names or order do not match");
            int n = header.split(",", -1).length;
            double[] w = parse(model.get(1), n + 1);
            String line;
            while ((line = reader.readLine()) != null) {
                double[] x = parse(line, n);
                double z = w[0];
                for (int i = 0; i < n; i++) z += w[i + 1] * x[i];
                System.out.println(1.0 / (1.0 + Math.exp(-z)));
            }
        }
    }
}

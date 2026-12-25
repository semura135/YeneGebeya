import { fireEvent, render, screen } from "@testing-library/react";
jest.mock("./Layout.css", () => ({}));
import Layout from "./Layout.jsx";

describe("Layout", () => {
  test("provides a skip link and main landmark", () => {
    render(
      <Layout>
        <h1>Home</h1>
      </Layout>,
    );
    expect(screen.getByRole("link", { name: "Skip to content" })).toHaveAttribute(
      "href",
      "#main-content",
    );
    expect(screen.getByRole("main")).toContainElement(screen.getByRole("heading", { name: "Home" }));
  });

  test("renders header and navigation landmarks", () => {
    render(
      <Layout
        header={<h1>Reports</h1>}
        navigation={<a href="/reports">Reports</a>}
        bottomNavigation={<a href="/log">Log</a>}
        variant="admin"
      >
        Content
      </Layout>,
    );
    expect(screen.getByRole("banner")).toBeVisible();
    expect(screen.getAllByRole("navigation")).toHaveLength(2);
  });

  test("supports a custom main id", () => {
    render(<Layout mainId="content">Custom</Layout>);
    expect(document.getElementById("content")).toBeInTheDocument();
  });

  test("skip link moves focus to the main landmark", () => {
    render(
      <Layout mainId="page-main">
        <h1>Page</h1>
      </Layout>,
    );
    const skipLink = screen.getByRole("link", { name: "Skip to content" });
    const main = document.getElementById("page-main");
    fireEvent.click(skipLink);
    expect(main).toHaveFocus();
  });

  test("admin layout exposes the same landmarks with bottom navigation", () => {
    render(
      <Layout
        variant="admin"
        bottomNavigation={<a href="/reports">Reports</a>}
      >
        Admin content
      </Layout>,
    );
    expect(document.querySelector(".yg-layout--admin")).toBeInTheDocument();
    expect(screen.getByRole("navigation", { name: "Primary tabs" })).toBeVisible();
  });
});
